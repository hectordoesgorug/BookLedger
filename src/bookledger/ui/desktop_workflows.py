"""Dear PyGui dialogs and user actions backed by existing library services."""

from __future__ import annotations

from array import array
import csv
from decimal import Decimal
from pathlib import Path
from queue import Empty, SimpleQueue
import threading
import webbrowser

import dearpygui.dearpygui as dpg
from PIL import Image, ImageOps

from bookledger import __version__
from bookledger.config import BOOK_CONDITIONS, COPY_STATUSES, DEFAULT_LOCATION
from bookledger.resources import (
    normalize_shop_url,
)
from bookledger.services.catalog import ValidationError, SALE_VOID_REASONS
from bookledger.services.description_shortener import shorten_description
from bookledger.services.isbn import normalize_isbn
from bookledger.services.updates import check_for_updates, desktop_package
from bookledger.ui import dpg_catalog as cr
from bookledger.ui.windows_dialogs import choose_file

IMAGE_FILTER = (
    "Images\0*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.tif;*.tiff\0All files\0*.*\0\0"
)
FORM_FIELDS = (
    ("isbn", "ISBN"),
    ("title", "Title *"),
    ("subtitle", "Subtitle"),
    ("author", "Author *"),
    ("genre", "Genre *"),
    ("publisher", "Publisher / Imprint"),
    ("publication_year", "Publication Year"),
    ("edition", "Edition"),
    ("page_count", "Page Count"),
    ("srp", "SRP (reference)"),
    ("book_details", "Book Details"),
    ("format", "Format *"),
    ("condition", "Condition *"),
    ("location", "Location"),
    ("price", "Price *"),
)


class DesktopWorkflows:
    """Event handlers use only Dear PyGui and the existing service layer."""

    def notice(self, title, message, action=None, *, choices=None, typed=None):
        if dpg.does_item_exist("notice"):
            dpg.delete_item("notice")
        with dpg.window(
            tag="notice",
            label=title,
            modal=True,
            autosize=True,
            width=550,
            no_close=True,
            no_resize=True,
        ):
            dpg.add_text(str(message), wrap=520)
            if choices:
                dpg.add_combo(
                    choices, default_value=choices[0], width=480, tag="notice-choice"
                )
            if typed:
                dpg.add_input_text(hint=f"Type {typed}", tag="notice-typed", width=480)

            def accept():
                if typed and dpg.get_value("notice-typed") != typed:
                    return
                value = dpg.get_value("notice-choice") if choices else None
                dpg.delete_item("notice")
                if action:
                    try:
                        action(value) if choices else action()
                    except Exception as exc:
                        self.notice("Operation failed", str(exc))

            with dpg.group(horizontal=True):
                dpg.add_button(label="Confirm" if action else "OK", callback=accept)
                if action:
                    dpg.add_button(
                        label="Cancel", callback=lambda: dpg.delete_item("notice")
                    )

    def _unfinished(self):
        self.notice(
            "Migration in progress",
            "This workflow has not yet been ported to Dear PyGui. The existing release remains available.",
        )

    def escape(self, *_):
        if dpg.does_item_exist("notice"):
            dpg.delete_item("notice")
        elif dpg.does_item_exist("edit-form"):
            self.form_close()
        elif dpg.does_item_exist("details-dialog"):
            self.details_close()
        elif dpg.does_item_exist("pref-dialog"):
            dpg.delete_item("pref-dialog")
        else:
            self.close_context()

    def _work(self, function, handler):
        if not hasattr(self, "_work_results"):
            self._work_results = SimpleQueue()

        def run():
            try:
                value = function()
            except Exception as exc:
                self._work_results.put((handler, None, exc))
            else:
                self._work_results.put((handler, value, None))
            if self.pacer and not getattr(self, "_closing", False):
                self.pacer.signal()

        threading.Thread(target=run, daemon=True).start()

    def poll_workflows(self):
        queue = getattr(self, "_work_results", None)
        if queue is not None:
            while True:
                try:
                    handler, value, error = queue.get_nowait()
                except Empty:
                    break
                handler(value, error)

    def _photo_preview(self):
        if getattr(self, "form_texture", None):
            dpg.configure_item("form-photo", texture_tag=self.blank, width=1, height=1)
            dpg.delete_item(self.form_texture)
            self.form_texture = None
        if not self.form_photo:
            return
        path = Path(self.form_photo)
        if not path.is_absolute():
            path = self.session.paths.data / path
        try:
            with Image.open(path) as src:
                image = ImageOps.contain(src.convert("RGBA"), (230, 345))
            self.form_texture = dpg.add_static_texture(
                image.width,
                image.height,
                array("f", (v / 255 for v in image.tobytes())),
                parent="textures",
            )
            dpg.configure_item(
                "form-photo",
                texture_tag=self.form_texture,
                width=image.width,
                height=image.height,
            )
            dpg.set_value("form-photo-label", path.name)
        except (OSError, ValueError):
            dpg.set_value("form-photo-label", "Photo unavailable")

    def form_open(self, cid=None):
        if dpg.does_item_exist("edit-form"):
            return
        existing = self.session.catalog.get_copy(cid) if cid is not None else {}
        if cid is not None and existing is None:
            return
        self.form_existing = existing
        self.form_photo = existing.get("photo_path", "") if existing else ""
        self.form_texture = None
        self.form_metadata = existing.get("metadata_source")
        self.form_metadata_status = existing.get("metadata_status") or "Manual entry"
        self.form_original = existing.get("book_details_original")
        self.form_shortened = existing.get("book_details_shortened")
        self.form_token = object()
        choices = {
            "genre": self.session.catalog.list_genres(),
            "format": self.session.catalog.list_formats(),
            "condition": BOOK_CONDITIONS,
            "location": self.session.catalog.list_locations(),
        }
        self.form_initial = {}

        def field(key, width=-1):
            label = dict(FORM_FIELDS)[key]
            raw = existing.get(key, "")
            if key in ("srp", "price"):
                minor = existing.get("srp_minor" if key == "srp" else "price_minor")
                raw = "" if minor is None else f"{Decimal(minor) / 100:.2f}"
                label += f" ({self.session.currency})"
            if key == "location" and not raw:
                raw = DEFAULT_LOCATION
            value = str(raw) if raw is not None else ""
            self.form_initial[key] = value
            dpg.add_text(label)
            if key in choices:
                dpg.add_combo(
                    list(choices[key]),
                    default_value=value,
                    width=width,
                    tag="form-" + key,
                )
            else:
                dpg.add_input_text(
                    default_value=value,
                    width=width,
                    tag="form-" + key,
                    multiline=key == "book_details",
                    height=90 if key == "book_details" else 0,
                    readonly=key == "srp",
                )
            dpg.add_text(
                "",
                tag="form-error-" + key,
                color=(235, 90, 90, 255),
                wrap=width if width > 0 else 525,
                show=False,
            )

        with dpg.window(
            tag="edit-form",
            label="Edit Book" if cid is not None else "Add Book",
            width=960,
            height=700,
            modal=True,
            no_close=True,
            no_collapse=True,
        ):
            with dpg.group(horizontal=True):
                with dpg.child_window(width=550, height=-1, border=True):
                    dpg.add_text("Bibliographic Details", color=cr.TEAL)
                    for key in ("title", "subtitle", "author", "isbn"):
                        field(key)
                    with dpg.group(horizontal=True):
                        dpg.add_button(
                            label="Look Up ISBN",
                            callback=self.form_lookup,
                            tag="lookup-button",
                        )
                        dpg.add_checkbox(
                            label="Override ISBN Validation", tag="form-override"
                        )
                    for pair in (
                        ("genre", "edition"),
                        ("publisher", "page_count"),
                        ("publication_year", "srp"),
                    ):
                        with dpg.group(horizontal=True):
                            for key in pair:
                                with dpg.group():
                                    field(key, 256)
                    field("book_details")
                    with dpg.group(horizontal=True):
                        dpg.add_button(label="Shorten", callback=self.form_shorten)
                        dpg.add_button(label="Review", callback=self.form_review)
                    dpg.add_separator()
                    dpg.add_text("Physical Copy Details", color=cr.TEAL)
                    for pair in (("format", "location"), ("condition", "price")):
                        with dpg.group(horizontal=True):
                            for key in pair:
                                with dpg.group():
                                    field(key, 256)
                    with dpg.group(horizontal=True):
                        dpg.add_button(label="Save Book", callback=self.form_save)
                        dpg.add_button(label="Refresh", callback=self.form_lookup)
                        dpg.add_button(label="Clear", callback=self.form_clear)
                        dpg.add_button(label="Close", callback=self.form_close)
                with dpg.child_window(width=-1, height=-1, border=True):
                    dpg.add_text("Photo Preview", color=cr.TEAL)
                    dpg.add_image(self.blank, tag="form-photo", width=230, height=345)
                    dpg.add_button(
                        label="Choose Photo *", callback=self.form_choose_photo
                    )
                    dpg.add_text("No Photo Selected", tag="form-photo-label", wrap=340)
                    dpg.add_text(
                        "",
                        tag="form-error-photo_path",
                        color=(235, 90, 90, 255),
                        wrap=340,
                        show=False,
                    )
                    dpg.add_separator()
                    dpg.add_text("Metadata Status", color=cr.TEAL)
                    dpg.add_text(
                        self.form_metadata_status, tag="form-lookup-status", wrap=340
                    )
                    for provider in self.session.metadata_lookup.providers:
                        dpg.add_text(
                            provider.name + ": Not attempted",
                            tag="form-provider-" + provider.name,
                            wrap=340,
                        )
        self._photo_preview()

    def form_payload(self):
        values = {key: dpg.get_value("form-" + key) for key, _ in FORM_FIELDS}
        values.update(
            photo_path=self.form_photo,
            isbn=normalize_isbn(values["isbn"]),
            location=values["location"] or DEFAULT_LOCATION,
            metadata_source=self.form_metadata,
            metadata_status=self.form_metadata_status,
            book_details_original=self.form_original,
            book_details_shortened=self.form_shortened,
        )
        return values

    def form_errors(self, errors):
        for key in (*[name for name, _ in FORM_FIELDS], "photo_path"):
            dpg.set_value("form-error-" + key, errors.get(key, ""))
            dpg.configure_item("form-error-" + key, show=bool(errors.get(key)))

    def form_choose_photo(self):
        path = choose_file(
            self.hwnd, self.session.paths.root, "Choose a Book Photo", IMAGE_FILTER
        )
        if not path:
            return
        try:
            compressed = self.session.photos.import_and_compress(path)
        except ValueError as exc:
            self.form_errors({"photo_path": str(exc)})
            return
        self.session.photos.discard_staged(self.form_photo)
        self.form_photo = str(compressed)
        self._photo_preview()

    def form_lookup(self):
        isbn = normalize_isbn(dpg.get_value("form-isbn"))
        if not isbn:
            return
        token = self.form_token
        dpg.configure_item("lookup-button", enabled=False)
        dpg.set_value("form-lookup-status", "Looking up ISBN.")

        def finished(result, error):
            if not dpg.does_item_exist("edit-form") or self.form_token is not token:
                return
            dpg.configure_item("lookup-button", enabled=True)
            if normalize_isbn(dpg.get_value("form-isbn")) != isbn:
                return
            if error:
                dpg.set_value("form-lookup-status", "Metadata unavailable")
                return
            self.form_metadata_status = result.status
            dpg.set_value("form-lookup-status", result.status)
            for name, status in result.provider_statuses.items():
                if dpg.does_item_exist("form-provider-" + name):
                    dpg.set_value("form-provider-" + name, name + ": " + status)
            if result.values:
                self.form_metadata = result.source
                for key, _ in FORM_FIELDS:
                    raw = result.values.get(key)
                    if (
                        key not in ("isbn", "price", "srp", "condition", "location")
                        and raw not in (None, "")
                        and not dpg.get_value("form-" + key)
                    ):
                        dpg.set_value("form-" + key, str(raw))

        self._work(lambda: self.session.metadata_lookup.lookup(isbn), finished)

    def form_shorten(self):
        original = dpg.get_value("form-book_details")
        shortened = shorten_description(original)
        if not shortened:
            self.notice(
                "Book Details Not Shortened",
                "No safe shorter version could be made from complete sentences.",
            )
            return
        self.form_original, self.form_shortened = original, shortened
        self.form_review()

    def form_review(self):
        if not self.form_original or not self.form_shortened:
            return
        self.notice(
            "Book Details comparison",
            f"Original:\n{self.form_original}\n\nShortened:\n{self.form_shortened}",
            lambda choice: dpg.set_value(
                "form-book_details",
                self.form_original if choice == "Original" else self.form_shortened,
            ),
            choices=["Original", "Shortened"],
        )

    def form_save(self):
        payload = self.form_payload()
        override = dpg.get_value("form-override")
        service = self.session.catalog
        errors = service.validate(payload, isbn_override=override)
        self.form_errors(errors)
        if errors:
            return

        def persist(book_id=None):
            try:
                if self.form_existing:
                    service.update_copy(
                        self.form_existing["copy_id"], payload, isbn_override=override
                    )
                else:
                    service.create_copy(
                        payload, isbn_override=override, existing_book_id=book_id
                    )
            except ValidationError as exc:
                self.form_errors(exc.errors)
                return
            self._close_form()
            self.show(self.page)

        if self.form_existing:
            persist()
            return
        isbn = payload.get("isbn")
        match = service.duplicate_by_isbn(isbn) if isbn else None
        if match:
            self.notice(
                "Existing ISBN",
                "Add another physical copy using the existing bibliographic record?",
                lambda: persist(match["id"]),
            )
            return
        if not isbn:
            matches = service.no_isbn_title_author_matches(
                payload["title"], payload["author"]
            )
            if matches:
                names = {f"{row['id']} - {row['title']}": row["id"] for row in matches}
                self.notice(
                    "Possible Duplicate",
                    "Select the existing bibliographic record, or create a separate record.",
                    lambda choice: persist(names.get(choice)),
                    choices=[*names, "Separate record"],
                )
                return
        persist()

    def _close_form(self):
        self.session.photos.discard_staged(self.form_photo)
        self.form_token = None
        if dpg.does_item_exist("edit-form"):
            dpg.delete_item("edit-form")
        if self.form_texture and dpg.does_item_exist(self.form_texture):
            dpg.delete_item(self.form_texture)
        self.form_texture = None

    def form_close(self):
        changed = any(
            dpg.get_value("form-" + key) != self.form_initial[key]
            for key, _ in FORM_FIELDS
        )
        changed |= self.form_photo != self.form_existing.get("photo_path", "")
        if changed:
            self.notice(
                "Discard unsaved entries?",
                "Your changes will not be saved.",
                self._close_form,
            )
        else:
            self._close_form()

    def form_clear(self):
        def clear():
            cid = self.form_existing.get("copy_id")
            self._close_form()
            self.form_open(cid)

        self.notice(
            "Clear Book Form?",
            "Discard the current unsaved changes and reset the form?",
            clear,
        )

    def workflow(self, action, cid=None):
        self.close_context()
        if action == "add":
            self.form_open()
            return
        if action == "backup":
            self.settings_action(3, "create_backup")
            return
        if cid is None:
            return
        row = self.session.catalog.get_copy(cid)
        if not row:
            return
        if action == "details":
            self.details(cid)
        elif action == "edit":
            self.form_open(cid)
        elif action == "delete":
            self.notice(
                "Delete Book",
                f"Move physical copy {row['copy_code']} to Trash?",
                lambda: self._mutation(lambda: self.session.lifecycle.trash_copy(cid)),
            )
        elif action in COPY_STATUSES:

            def change(reason=None):
                self._mutation(
                    lambda: self.session.catalog.change_status(
                        cid, action, void_reason=reason
                    )
                )

            if row["status"] == "Sold" and action != "Sold":
                self.notice(
                    "Void Sale and Change Status",
                    "Choose a reason for reversing the sale.",
                    change,
                    choices=list(SALE_VOID_REASONS),
                )
            elif self.session.catalog.status_change_requires_confirmation(
                row["status"], action
            ):
                self.notice(
                    "Confirm Status Change",
                    f"Mark {row['copy_code']} as {action}?",
                    change,
                )
            else:
                change()
        elif action == "poster":
            templates = self.session.posters.list_templates()
            if not templates:
                self.notice(
                    "Create Poster", "Create a poster template in Settings first."
                )
                return
            labels = {str(t["name"]): t for t in templates}
            self.notice(
                "Create Poster",
                "Choose a saved template.",
                lambda name: self.notice(
                    "Poster saved", self.session.posters.export(labels[name], row)
                ),
                choices=list(labels),
            )

    def _mutation(self, fn):
        fn()
        self.show(self.page)

    def theme_changed(self, sender, value):
        self.session._active_theme = (
            "bootstrap-dark" if value == "Dark" else "bootstrap-light"
        )
        self.session.config_store.set(
            ("preferences", "theme"), self.session._active_theme
        )
        self.appearance = value
        self.reset_colors()

    def accent_changed(self, sender, value):
        self.session.config_store.set(("preferences", "accent"), value)
        self.session._accent_name = value
        self.reset_colors()

    def save_logo_link(self):
        try:
            self.session.config_store.set(
                ("preferences", "shop_url"),
                normalize_shop_url(dpg.get_value("logo-link")),
            )
        except ValueError as exc:
            self.notice("Invalid URL", str(exc))

    def logging_changed(self, sender, value):
        self.session.config_store.set(("logging", "enabled"), bool(value))
        self.session._logging_enabled = bool(value)
        warning = self.session.configure_logging(bool(value))
        if warning:
            self.notice("Logging", warning)

    def api_action(self, pid, action):
        value = dpg.get_value("api-" + pid).strip()

        def save():
            self.session.config_store.set(
                ("api_keys", pid), value if action == "Save" else ""
            )
            self.session.refresh_metadata()
            self.show("Settings")
            dpg.set_value("settings-tabs", "setting-tab-2")

        if action == "Save":
            save()
        elif action == "Remove":
            self.notice("Remove API credential?", "Remove the saved credential?", save)
        else:
            self._unfinished()

    def poster_upload(self):
        path = choose_file(
            self.hwnd, self.session.paths.root, "Choose poster background", IMAGE_FILTER
        )
        if not path:
            return
        try:
            self.poster_ref, _ = self.session.posters.add_background(path)
            self.poster_elements = []
            self.poster_selected = None
            self.poster_draw()
            dpg.set_value("poster-message", "Background loaded.")
        except Exception as exc:
            dpg.set_value("poster-message", str(exc))

    def poster_discard(self):
        selected = dpg.get_value("poster-select")
        row = next((t for t in self.template_rows if t["name"] == selected), None)
        if row:

            def discard():
                self.session.posters.discard_template(row["id"])
                self.show("Settings")
                dpg.set_value("settings-tabs", "setting-tab-4")

            self.notice("Discard Template", "Remove this saved template?", discard)

    def update_check(self, *_):
        dpg.configure_item("update-check", enabled=False)
        dpg.set_value("update-message", "Checking for updates.")

        def done(result, error):
            if not dpg.does_item_exist("update-check"):
                return
            dpg.configure_item("update-check", enabled=True)
            if error:
                dpg.set_value("update-message", "Update check failed.")
                return
            dpg.set_value(
                "update-versions",
                f"Installed: {result.installed}   Available: {result.available or 'Unknown'}",
            )
            dpg.set_value("update-message", f"{result.state}: {result.message}")
            dpg.set_value("update-notes", result.notes)
            self.update_result = result
            dpg.configure_item(
                "update_open_release",
                enabled=bool(result.release_url),
                callback=lambda: webbrowser.open(result.release_url),
            )

        self._work(lambda: check_for_updates(__version__, desktop_package()), done)

    def settings_action(self, tab, method):
        session = self.session

        def refresh():
            self.show("Settings")
            dpg.set_value("settings-tabs", "setting-tab-" + str(tab))

        try:
            if method == "create_backup":
                path = session.backups.create_backup()
                self.notice("Backup complete", f"Backup saved to:\n{path}")
            elif method == "verify_database":
                report = session.verifier.verify()
                self.notice("Database check", report.message)
            elif method == "restore_latest":
                cid = session.lifecycle.restore_latest()
                refresh()
                self.notice(
                    "Undo Delete",
                    f"Restored Copy ID {cid}" if cid else "Trash is empty.",
                )
            elif method == "retry_storage_recovery":
                errors = session.lifecycle.retry_pending_operations()
                self.notice(
                    "Storage recovery",
                    "\n".join(errors) if errors else "Recovery completed.",
                )
            elif method == "clear_trash":
                self.notice(
                    "Permanently Clear Trash?",
                    "This permanently removes trashed copies, their sales history and unshared photos.",
                    lambda: self._mutation(session.lifecycle.clear_trash),
                )
            elif method == "restore_backup":
                path = choose_file(
                    self.hwnd,
                    session.paths.backups,
                    "Choose BookLedger backup",
                    "ZIP archives\0*.zip\0\0",
                )
                if not path:
                    return
                valid, message = session.backups.verify_archive(path)
                if not valid:
                    self.notice("Backup verification failed", message)
                    return

                def restore():
                    recovery = session.backups.restore_backup(path)
                    session.currency = session.currency_service.reconcile()
                    refresh()
                    self.notice(
                        "Restore complete",
                        f"Snapshot restored. Recovery point: {recovery.name}. Restart BookLedger.",
                    )

                self.notice(
                    "Restore backup?",
                    "Restoring replaces the library, photos and configuration. A recovery backup is saved first.",
                    restore,
                )
            elif method == "export_inventory_csv":
                path = choose_file(
                    self.hwnd,
                    session.paths.root,
                    "Export inventory",
                    "CSV files\0*.csv\0\0",
                    "bookledger-inventory.csv",
                    True,
                    "csv",
                )
                if path:
                    rows = session.catalog.list_copies()
                    cols = (
                        "copy_id",
                        "copy_code",
                        "copy_number",
                        "title",
                        "author",
                        "isbn",
                        "genre",
                        "publisher",
                        "publication_year",
                        "edition",
                        "page_count",
                        "book_details",
                        "srp_minor",
                        "format",
                        "condition",
                        "location",
                        "price_minor",
                        "status",
                        "metadata_source",
                        "metadata_status",
                    )
                    with path.open("w", encoding="utf-8", newline="") as f:
                        writer = csv.writer(f)
                        writer.writerow(
                            tuple(x.replace("_", " ").title() for x in cols)
                        )
                        for row in rows:
                            writer.writerow(
                                [
                                    f"{Decimal(row[k]) / 100:.2f}"
                                    if k in ("price_minor", "srp_minor")
                                    and row.get(k) is not None
                                    else row.get(k, "")
                                    for k in cols
                                ]
                            )
                    self.notice("CSV export complete", str(path))
            elif method == "view_log":
                if session.paths.log_file.exists():
                    session._open_path(session.paths.log_file)
                else:
                    self.notice("Diagnostic log", "No log has been written.")
            elif method == "_clear_shop_url":
                session.config_store.set(("preferences", "shop_url"), "")
                refresh()
            else:
                self._unfinished()
        except Exception as exc:
            self.notice("Operation failed", str(exc))

    def close(self):
        self._closing = True
        if dpg.does_item_exist("edit-form"):
            self._close_form()
        self.session.close()
        super().close()
