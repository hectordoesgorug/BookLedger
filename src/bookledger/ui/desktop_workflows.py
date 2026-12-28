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
from bookledger.ui.windows_dialogs import choose_file

IMAGE_FILTER = (
    "Images\0*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.tif;*.tiff\0All files\0*.*\0\0"
)
FORM_FIELDS = (
    ("isbn", "ISBN (Optional)"),
    ("title", "Title *"),
    ("subtitle", "Subtitle (Optional)"),
    ("author", "Author *"),
    ("genre", "Genre *"),
    ("publisher", "Publisher / Imprint"),
    ("publication_year", "Publication Year"),
    ("edition", "Edition"),
    ("page_count", "Page Count"),
    ("srp", "SRP"),
    ("book_details", "Book Details/Synopsis"),
    ("format", "Format *"),
    ("condition", "Condition *"),
    ("location", "Location"),
    ("price", "Price *"),
)


class DesktopWorkflows:
    """Event handlers use only Dear PyGui and the existing service layer."""

    def _dialog_window(self, *, tag, label, width, height=0, autosize=False):
        """Create a fixed, viewport-centered modal using its preferred size."""
        from bookledger.ui.dpg_window import client_size

        if not hasattr(self, "_dialog_sizes"):
            self._dialog_sizes = {}
        self._dialog_sizes[tag] = (width, height, autosize)
        vw, vh = client_size(self.hwnd)
        w, h = min(width, max(100, vw - 8)), min(height, max(100, vh - 8))
        return dpg.window(
            tag=tag,
            label=label,
            width=w,
            height=h,
            pos=(max(4, (vw - w) // 2), max(4, (vh - (h or 160)) // 2)),
            modal=True,
            autosize=autosize,
            no_close=True,
            no_move=True,
            no_resize=True,
            no_collapse=True,
            no_open_over_existing_popup=False,
            max_size=(max(100, vw - 8), max(100, vh - 8)),
        )

    def _modal_open(self):
        return any(
            dpg.does_item_exist(tag) for tag in getattr(self, "_dialog_sizes", {})
        )

    def _dismiss_notice(self):
        if dpg.does_item_exist("notice"):
            dpg.delete_item("notice")
        suspended = getattr(self, "_notice_suspended", ())
        self._notice_suspended = ()
        for tag in suspended:
            if dpg.does_item_exist(tag):
                dpg.show_item(tag)

    def notice(self, title, message, action=None, *, choices=None, typed=None):
        if dpg.does_item_exist("notice"):
            self._dismiss_notice()
        # Dear PyGui root modals cannot stack reliably. Temporarily suspend the
        # prior modal without deleting its controls or unsaved field values.
        self._notice_suspended = tuple(
            tag
            for tag in getattr(self, "_dialog_sizes", {})
            if tag != "notice" and dpg.does_item_exist(tag) and dpg.is_item_shown(tag)
        )
        for tag in self._notice_suspended:
            dpg.hide_item(tag)
        with self._dialog_window(
            tag="notice",
            label=title,
            autosize=True,
            width=550,
        ):
            dpg.add_text(str(message), wrap=520)
            if choices:
                dpg.add_combo(choices, default_value="", width=480, tag="notice-choice")
            if typed:
                dpg.add_input_text(hint=f"Type {typed}", tag="notice-typed", width=480)

            def accept():
                if typed and dpg.get_value("notice-typed") != typed:
                    return
                value = dpg.get_value("notice-choice") if choices else None
                if choices and value not in choices:
                    return
                self._dismiss_notice()
                if action:
                    try:
                        action(value) if choices else action()
                    except Exception as exc:
                        self.notice("Operation failed", str(exc))

            with dpg.group(horizontal=True):
                dpg.add_button(
                    label="Confirm" if action else "OK",
                    callback=accept,
                    tag="notice-confirm",
                )
                if action:
                    dpg.add_button(
                        label="Cancel",
                        callback=self._dismiss_notice,
                        tag="notice-cancel",
                    )

    def _unfinished(self):
        self.notice(
            "Migration in progress",
            "This workflow has not yet been ported to Dear PyGui. The existing release remains available.",
        )

    def escape(self, *_):
        if dpg.does_item_exist("notice"):
            self._dismiss_notice()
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
        dpg.configure_item("form-photo-empty", show=not bool(self.form_photo))
        if not self.form_photo:
            return
        path = Path(self.form_photo)
        if not path.is_absolute():
            path = self.session.paths.data / path
        try:
            with Image.open(path) as src:
                image = ImageOps.contain(
                    src.convert("RGBA"), (330, self.form_preview_height - 20)
                )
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
                pos=(
                    max(6, (350 - image.width) // 2),
                    max(8, (self.form_preview_height - image.height) // 2),
                ),
            )
            dpg.set_value("form-photo-label", path.name)
        except (OSError, ValueError):
            dpg.set_value("form-photo-label", "Photo unavailable")

    def form_open(self, cid=None, *, capture=None, batch=None):
        if dpg.does_item_exist("edit-form"):
            return
        existing = self.session.catalog.get_copy(cid) if cid is not None else {}
        if cid is not None and existing is None:
            return
        self.form_existing = existing
        self.form_incoming = (batch, capture["capture_uuid"]) if capture else None
        self.form_photo = existing.get("photo_path", "") if existing else ""
        if capture:
            self.form_photo = str(capture["photo_path"])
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
        providers = tuple(getattr(self.session.metadata_lookup, "providers", ()))
        self.form_preview_height = 510 if not providers else 420

        def field(key, width=-1, label_width=140):
            label = dict(FORM_FIELDS)[key]
            raw = existing.get(key, "")
            if key in ("srp", "price"):
                minor = existing.get("srp_minor" if key == "srp" else "price_minor")
                raw = "" if minor is None else f"{Decimal(minor) / 100:.2f}"
                label += f" ({self.session.currency})"
            if key == "isbn" and capture:
                raw = capture.get("isbn") or ""
            if key == "location" and not raw:
                raw = DEFAULT_LOCATION
            value = str(raw) if raw is not None else ""
            self.form_initial[key] = value
            width = 530 if width < 0 else width
            with dpg.group(horizontal=True):
                dpg.add_text(label, tag="form-label-" + key)
                measured = dpg.get_text_size(label)[0]
                dpg.add_spacer(width=max(0, label_width - measured - 12))
                control = max(90, width - label_width) if width > 300 else 126
                if key in choices:
                    dpg.add_combo(
                        list(choices[key]),
                        default_value=value,
                        width=control,
                        tag="form-" + key,
                    )
                else:
                    dpg.add_input_text(
                        default_value=value,
                        width=control,
                        tag="form-" + key,
                        multiline=key == "book_details",
                        height=90 if key == "book_details" else 0,
                        readonly=key == "srp"
                        or (key == "price" and existing.get("status") == "Sold"),
                        hint="No Data"
                        if key
                        in (
                            "publisher",
                            "publication_year",
                            "edition",
                            "page_count",
                            "srp",
                            "book_details",
                        )
                        else "",
                    )
            dpg.add_text(
                "",
                tag="form-error-" + key,
                color=(235, 90, 90, 255),
                wrap=width if width > 0 else 525,
                show=False,
            )
            if key == "price" and existing.get("status") == "Sold":
                dpg.add_text(
                    "Price is locked while Sold. Change status before editing.",
                    wrap=250,
                )

        with self._dialog_window(
            tag="edit-form",
            label="Edit Book" if cid is not None else "Add Book",
            width=960,
            height=700,
        ):
            dpg.bind_item_theme("edit-form", self.form_window_theme)
            with dpg.group(horizontal=True):
                with dpg.child_window(width=550, height=-1, border=False):
                    with self.panel(428):
                        self.heading("Bibliographic Details", dpg.top_container_stack())
                        for key in ("title", "subtitle", "author", "isbn"):
                            field(key)
                        with dpg.group(horizontal=True):
                            dpg.add_spacer(width=134)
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
                            with dpg.group(horizontal=True, horizontal_spacing=16):
                                for column, key in enumerate(pair):
                                    with dpg.group():
                                        field(key, 256, 140 if column == 0 else 122)
                        details_value = existing.get("book_details") or ""
                        self.form_initial["book_details"] = str(details_value)
                        with dpg.group(horizontal=True):
                            dpg.add_text("Book Details/Synopsis")
                            dpg.add_spacer(
                                width=max(
                                    0,
                                    530
                                    - dpg.get_text_size("Book Details/Synopsis")[0]
                                    - 74
                                    - 158
                                    - 18,
                                )
                            )
                            self.styled_button(
                                "Shorten", self.form_shorten, outline=True, width=74
                            )
                            self.styled_button(
                                "Review saved versions",
                                self.form_review,
                                outline=True,
                                width=158,
                            )
                        with dpg.group(horizontal=True):
                            dpg.add_spacer(width=134)
                            dpg.add_input_text(
                                tag="form-book_details",
                                default_value=str(details_value),
                                multiline=True,
                                height=82,
                                width=390,
                                hint="No Data",
                            )
                        dpg.add_text(
                            "",
                            tag="form-error-book_details",
                            color=(235, 90, 90, 255),
                            wrap=530,
                            show=False,
                        )
                    dpg.add_spacer(height=6)
                    with self.panel(150):
                        self.heading("Physical Copy Details", dpg.top_container_stack())
                        for pair in (("format", "location"), ("condition", "price")):
                            with dpg.group(horizontal=True, horizontal_spacing=16):
                                for column, key in enumerate(pair):
                                    with dpg.group():
                                        field(key, 256, 140 if column == 0 else 122)
                        with dpg.group(horizontal=True):
                            dpg.add_text("Copy Photo *")
                            dpg.add_spacer(
                                width=max(
                                    0, 140 - dpg.get_text_size("Copy Photo *")[0] - 12
                                )
                            )
                            with dpg.child_window(
                                width=258, height=27, border=False, no_scrollbar=True
                            ):
                                dpg.add_text(
                                    "No Photo Selected",
                                    tag="form-photo-label",
                                    wrap=248,
                                )
                            self.styled_button(
                                "Choose Photo",
                                self.form_choose_photo,
                                width=126,
                                tag="form-choose-photo",
                            )
                        dpg.add_text(
                            "",
                            tag="form-error-photo_path",
                            color=(235, 90, 90, 255),
                            wrap=520,
                            show=False,
                        )
                    with dpg.group(horizontal=True):
                        self.icon_action(
                            "Save Book",
                            "form-save.svg",
                            self.form_save,
                            width=130,
                            height=34,
                            primary=True,
                            tag="form-save",
                        )
                        self.icon_action(
                            "Refresh",
                            "form-refresh.svg",
                            self.form_lookup,
                            width=130,
                            height=34,
                            outline=True,
                            tag="form-refresh",
                        )
                        self.icon_action(
                            "Clear",
                            "form-eraser.svg",
                            self.form_clear,
                            width=130,
                            height=34,
                            danger=True,
                            tag="form-clear",
                        )
                        self.icon_action(
                            "Cancel",
                            "form-close.svg",
                            self.form_close,
                            width=130,
                            height=34,
                            tag="form-cancel",
                        )
                    if capture:
                        dpg.add_button(
                            label="Discard Incoming Capture",
                            callback=lambda: self.discard_incoming(True),
                            width=-1,
                        )
                with dpg.child_window(width=-1, height=-1, border=False):
                    with self.panel(self.form_preview_height + 43, scroll=False):
                        self.heading("Photo Preview", dpg.top_container_stack())
                        with dpg.child_window(
                            width=-1,
                            height=self.form_preview_height,
                            border=True,
                            tag="form-photo-area",
                            no_scrollbar=True,
                            no_scroll_with_mouse=True,
                        ):
                            dpg.bind_item_theme("form-photo-area", self._bound_theme)
                            dpg.add_image(
                                self.blank, tag="form-photo", width=1, height=1
                            )
                            dpg.add_text(
                                "No Photo Selected",
                                tag="form-photo-empty",
                                pos=(
                                    max(
                                        0,
                                        (
                                            350
                                            - dpg.get_text_size("No Photo Selected")[0]
                                        )
                                        // 2,
                                    ),
                                    self.form_preview_height // 2 - 10,
                                ),
                            )
                    dpg.add_spacer(height=6)
                    with self.panel(90 if not providers else 183):
                        self.heading("Metadata Status", dpg.top_container_stack())
                        dpg.add_text(
                            self.form_metadata_status,
                            tag="form-lookup-status",
                            wrap=340,
                        )
                        for provider in providers:
                            item = dpg.add_text(
                                provider.name + ": Not attempted",
                                tag="form-provider-" + provider.name,
                                wrap=340,
                            )
                            dpg.bind_item_font(item, self.small_font)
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
        if not isbn or getattr(self, "_lookup_busy", None) is self.form_token:
            return
        token = self.form_token
        self._lookup_busy = token
        dpg.configure_item("lookup-button", enabled=False)
        dpg.set_value("form-lookup-status", "Looking up ISBN.")
        if not hasattr(self, "_work_results"):
            self._work_results = SimpleQueue()

        def valid():
            return (
                dpg.does_item_exist("edit-form")
                and self.form_token is token
                and normalize_isbn(dpg.get_value("form-isbn")) == isbn
            )

        def on_status(name, status):
            def apply(value, error):
                tag = "form-provider-" + name
                if valid() and dpg.does_item_exist(tag):
                    dpg.set_value(tag, name + ": " + status)

            self._work_results.put((apply, None, None))

        def finished(result, error):
            if self._lookup_busy is token:
                self._lookup_busy = None
            if not dpg.does_item_exist("edit-form") or self.form_token is not token:
                return
            dpg.configure_item("lookup-button", enabled=True)
            if not valid():
                return
            if error:
                self.form_metadata_status = "Metadata unavailable"
                dpg.set_value("form-lookup-status", self.form_metadata_status)
                return
            self.form_metadata_status = result.status
            dpg.set_value("form-lookup-status", result.status)
            for name, status in result.provider_statuses.items():
                on_status(name, status)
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
                        if (
                            key == "book_details"
                            and self.form_original is None
                            and self.form_shortened is None
                        ):
                            self.form_original = str(raw).strip()

        self._work(
            lambda: self.session.metadata_lookup.lookup(
                isbn, on_provider_status=on_status
            ),
            finished,
        )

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
                        payload,
                        isbn_override=override,
                        existing_book_id=book_id,
                        copy_uuid=self.form_incoming[1] if self.form_incoming else None,
                    )
            except ValidationError as exc:
                self.form_errors(exc.errors)
                return
            except Exception as exc:
                self.notice("Save failed", str(exc))
                return
            self.session._log_event(
                "physical_copy_edited" if self.form_existing else "physical_copy_added",
                copy_id=self.form_existing.get("copy_id")
                if self.form_existing
                else None,
            )
            incoming = self.form_incoming
            self._close_form()
            self.show(self.page)
            if incoming:
                self.finish_incoming(*incoming)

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
        if self.form_incoming:
            self.discard_incoming()
            return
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
        if self.form_incoming:
            self.discard_incoming(True)
            return

        def clear():
            self.form_token = object()
            self._lookup_busy = None
            dpg.configure_item("lookup-button", enabled=True)
            for key, _ in FORM_FIELDS:
                value = (
                    DEFAULT_LOCATION
                    if key == "location"
                    else self.form_initial["price"]
                    if key == "price" and self.form_existing.get("status") == "Sold"
                    else ""
                )
                dpg.set_value("form-" + key, value)
            self.session.photos.discard_staged(self.form_photo)
            self.form_photo = ""
            self.form_metadata = None
            self.form_metadata_status = "Manual entry"
            self.form_original = None
            self.form_shortened = None
            dpg.set_value("form-override", False)
            dpg.set_value("form-photo-label", "No Photo Selected")
            dpg.set_value("form-lookup-status", "Manual entry")
            self.form_errors({})
            self._photo_preview()

        self.notice(
            "Clear Book Form?",
            "Discard the current unsaved entries and reset the form?",
            clear,
        )

    def workflow(self, action, cid=None):
        self.close_context()
        if action == "add":
            if getattr(self, "mobile_reception", False):
                return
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
            if row["status"] == "Sold":
                self.notice(
                    "Create Poster", "A poster cannot be generated for a Sold copy."
                )
                return
            if row["status"] == "Not for Sale":
                self.notice(
                    "Create Poster",
                    "This copy is marked Not for Sale. Generate a poster anyway?",
                    lambda: self.poster_for_copy(row),
                )
            else:
                self.poster_for_copy(row)

    def poster_for_copy(self, row):
        templates = self.session.posters.list_templates()
        if not templates:
            self.notice(
                "Create Poster",
                "Create or select a poster template first in Settings / Poster Setup.",
            )
            return
        template_id = self.session.config_store.get(
            ("preferences", "poster_template_id")
        )
        template = next(
            (item for item in templates if item["id"] == template_id), templates[0]
        )
        if dpg.does_item_exist("copy-poster-dialog"):
            dpg.delete_item("copy-poster-dialog")
        self.copy_poster_row = row
        self.copy_poster_template = template
        self.copy_poster_texture = None
        with self._dialog_window(
            tag="copy-poster-dialog",
            label="Create Poster",
            width=580,
            height=700,
        ):
            if len(str(row.get("title") or "").strip()) > 50 and any(
                el.get("field") == "Title" for el in template["elements"]
            ):
                dpg.add_input_text(
                    label="Shorter title (poster only)",
                    tag="copy-poster-title",
                    width=345,
                )
                dpg.add_button(label="Preview", callback=self.preview_copy_poster)
            dpg.add_image(self.blank, tag="copy-poster-image", width=1, height=1)
            dpg.add_text("", tag="copy-poster-error", wrap=550)
            with dpg.group(horizontal=True):
                dpg.add_button(label="Export Poster", callback=self.export_copy_poster)
                dpg.add_button(label="Close", callback=self.close_copy_poster)
        if not dpg.does_item_exist("copy-poster-title"):
            self.preview_copy_poster()

    def preview_copy_poster(self):
        title = (
            dpg.get_value("copy-poster-title")
            if dpg.does_item_exist("copy-poster-title")
            else None
        )
        try:
            image = self.session.posters.render(
                self.copy_poster_template, self.copy_poster_row, shortened_title=title
            ).convert("RGBA")
            image.thumbnail((530, 550))
            if self.copy_poster_texture:
                dpg.configure_item("copy-poster-image", texture_tag=self.blank)
                dpg.delete_item(self.copy_poster_texture)
            self.copy_poster_texture = dpg.add_static_texture(
                image.width,
                image.height,
                array("f", (v / 255 for v in image.tobytes())),
                parent="textures",
            )
            dpg.configure_item(
                "copy-poster-image",
                texture_tag=self.copy_poster_texture,
                width=image.width,
                height=image.height,
            )
            dpg.set_value("copy-poster-error", "")
        except Exception as exc:
            dpg.set_value("copy-poster-error", str(exc))

    def export_copy_poster(self):
        title = (
            dpg.get_value("copy-poster-title")
            if dpg.does_item_exist("copy-poster-title")
            else None
        )
        row = self.copy_poster_row
        output = self.session.paths.posters / f"{row['copy_code']}.png"

        def export():
            try:
                result = self.session.posters.export(
                    self.copy_poster_template, row, shortened_title=title
                )
            except Exception as exc:
                dpg.set_value("copy-poster-error", str(exc))
                return
            self.close_copy_poster()
            self.notice("Poster saved", result)

        if output.exists():
            self.notice(
                "Replace poster", f"{output.name} already exists. Replace it?", export
            )
        else:
            export()

    def close_copy_poster(self):
        if dpg.does_item_exist("copy-poster-dialog"):
            dpg.delete_item("copy-poster-dialog")
        if self.copy_poster_texture and dpg.does_item_exist(self.copy_poster_texture):
            dpg.delete_item(self.copy_poster_texture)
        self.copy_poster_texture = None

    def _mutation(self, fn):
        try:
            fn()
        except Exception as exc:
            self.notice("Operation failed", str(exc))
            return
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
            url = normalize_shop_url(dpg.get_value("logo-link"))
            if url is None:
                raise ValueError("Enter a valid HTTP or HTTPS shop URL.")
            self.session.config_store.set(("preferences", "shop_url"), url)
            self.notice("Shop link", "Shop link saved.")
        except ValueError as exc:
            self.notice("Invalid URL", str(exc))

    def logging_changed(self, sender, value):
        self.session.config_store.set(("logging", "enabled"), bool(value))
        self.session._logging_enabled = bool(value)
        warning = self.session.configure_logging(bool(value))
        for method in ("view_log", "clear_log"):
            if dpg.does_item_exist("storage-" + method):
                dpg.configure_item("storage-" + method, enabled=bool(value))
        if dpg.does_item_exist("logging-state"):
            dpg.set_value(
                "logging-state",
                warning or ("Logging is enabled." if value else "Logging is off."),
            )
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
            self.settings_select(2)

        if action == "Save":
            save()
        elif action == "Remove":
            self.notice("Remove API credential?", "Remove the saved credential?", save)
        else:
            self.test_credential(pid, value)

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
                self.settings_select(4)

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
            self.settings_select(tab)

        try:
            if method == "create_backup":
                path = session.backups.create_backup()
                session._log_event("backup_created")
                self.notice("Backup complete", f"Backup saved to:\n{path}")
            elif method == "verify_database":
                report = session.verifier.verify()
                session._log_event(
                    "database_verified" if report.ok else "database_verification_failed"
                )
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
                    session._log_event("backup_restored")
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
            elif method == "open_isbn_lookup_test":
                self.lookup_diagnostic()
            elif method == "export_apk":
                self.export_apk()
            elif method == "_change_shop_logo":
                self.shop_logo()
            elif method == "_clear_shop_logo":
                self.shop_logo(True)
            elif method == "clear_log":
                self.clear_log()
            elif method == "purge_data":
                self.purge_data()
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
        cancel = getattr(self, "update_cancel", None)
        if cancel:
            cancel.set()
        self.session.close()
        super().close()

    def update_refresh_view(self):
        result = getattr(self, "update_result", None)
        busy = bool(getattr(self, "update_cancel", None))
        if not dpg.does_item_exist("update-check"):
            return
        if result:
            dpg.set_value(
                "update-versions",
                f"Installed: {result.installed}   Available: {result.available or 'Unknown'}",
            )
            dpg.set_value("update-message", f"{result.state}: {result.message}")
            dpg.set_value("update-notes", result.notes)
        dpg.configure_item("update-check", enabled=not busy)
        if dpg.does_item_exist("update_open_release"):
            dpg.configure_item(
                "update_open_release", enabled=bool(result and result.release_url)
            )
            dpg.configure_item(
                "update_download",
                enabled=bool(
                    result and result.state == "Update Available" and not busy
                ),
            )
            dpg.configure_item("update_cancel_download", enabled=busy)
            dpg.configure_item(
                "update_open_download_folder",
                enabled=bool(getattr(self, "verified_update", None)),
            )

    def update_open_release(self):
        result = getattr(self, "update_result", None)
        if result and result.release_url:
            webbrowser.open(result.release_url)

    def update_download(self):
        from bookledger.services.update_download import (
            download_update,
            DownloadCancelled,
        )

        result = getattr(self, "update_result", None)
        if (
            not result
            or result.state != "Update Available"
            or getattr(self, "update_cancel", None)
        ):
            return
        cancel = threading.Event()
        self.update_cancel = cancel
        self.verified_update = None
        self.update_refresh_view()
        dpg.configure_item("update-status", show=True)
        dpg.configure_item("update-progress", show=True)
        dpg.set_value("update-status", "Downloading and verifying update.")

        def progress(state, received, total):
            self._work_results.put(
                (
                    lambda value, error: self.update_progress(*value),
                    (state, received, total),
                    None,
                )
            )

        if not hasattr(self, "_work_results"):
            self._work_results = SimpleQueue()

        def done(path, error):
            self.update_cancel = None
            self.verified_update = path if error is None else None
            self.update_refresh_view()
            if dpg.does_item_exist("update-status"):
                message = (
                    "Download canceled."
                    if isinstance(error, DownloadCancelled)
                    else str(error)
                    if error
                    else f"Verified: {path.name}. Close BookLedger and follow the manual installation instructions."
                )
                dpg.set_value("update-status", message)

        staging = (
            self.session.paths.root / "update-downloads"
            if self.session.isolated
            else None
        )
        self._work(
            lambda: download_update(result, cancel, staging=staging, progress=progress),
            done,
        )

    def update_progress(self, state, received, total):
        if dpg.does_item_exist("update-progress"):
            dpg.set_value("update-progress", received / max(1, total))
            dpg.set_value("update-status", f"{state}: {received:,} / {total:,} bytes")

    def update_cancel_download(self):
        cancel = getattr(self, "update_cancel", None)
        if cancel:
            cancel.set()
            dpg.set_value("update-status", "Canceling download.")

    def update_open_download_folder(self):
        path = getattr(self, "verified_update", None)
        if path:
            self.session._open_path(path.parent)

    def lookup_diagnostic(self):
        if dpg.does_item_exist("lookup-diagnostic"):
            dpg.delete_item("lookup-diagnostic")
        with self._dialog_window(
            tag="lookup-diagnostic",
            label="ISBN Lookup Test",
            width=630,
            height=520,
        ):
            dpg.add_input_text(
                label="ISBN",
                tag="diagnostic-isbn",
                default_value="9780306406157",
                width=360,
            )
            dpg.add_button(
                label="Test Lookup",
                callback=self.run_lookup_diagnostic,
                tag="diagnostic-run",
            )
            dpg.add_input_text(
                tag="diagnostic-results",
                multiline=True,
                readonly=True,
                width=-1,
                height=395,
            )
            dpg.add_button(
                label="Close", callback=lambda: dpg.delete_item("lookup-diagnostic")
            )

    def run_lookup_diagnostic(self):
        isbn = normalize_isbn(dpg.get_value("diagnostic-isbn"))
        if not isbn:
            return
        dpg.configure_item("diagnostic-run", enabled=False)
        dpg.set_value("diagnostic-results", "Testing configured providers.")

        def done(result, error):
            if not dpg.does_item_exist("diagnostic-run"):
                return
            dpg.configure_item("diagnostic-run", enabled=True)
            if error:
                dpg.set_value("diagnostic-results", "Lookup failed.")
                return
            lines = [
                result.status,
                *[f"{k}: {v}" for k, v in result.provider_statuses.items()],
                "",
                *[f"{k}: {v}" for k, v in result.values.items()],
            ]
            dpg.set_value("diagnostic-results", "\n".join(lines))

        self._work(lambda: self.session.metadata_lookup.lookup(isbn), done)

    def test_credential(self, pid, value):
        from bookledger.provider_registry import PROVIDERS_BY_ID

        def done(result, error):
            if error:
                self.notice("Sample metadata lookup", "Lookup failed.")
                return
            message = result.status
            if result.failure_kind:
                message += f" ({result.failure_kind})"
            self.notice("Sample metadata lookup", message)

        self._work(
            lambda: PROVIDERS_BY_ID[pid].factory(value).lookup("9780306406157"), done
        )

    def preference_move(self, kind, direction):
        catalog = self.session.catalog
        values = list(
            getattr(
                catalog, "list_" + ("locations" if kind == "location" else kind + "s")
            )()
        )
        current = dpg.get_value("pref-" + kind)
        if current not in values:
            return
        index = values.index(current)
        target = index + direction
        if not 0 <= target < len(values):
            return
        # Not Specified remains the fixed location default.
        if kind == "location" and (
            current == DEFAULT_LOCATION or values[target] == DEFAULT_LOCATION
        ):
            return
        values[index], values[target] = values[target], values[index]
        self.session.config_store.set(
            (
                "preferences",
                {"genre": "genres", "format": "formats", "location": "locations"}[kind],
            ),
            values,
        )
        dpg.configure_item("pref-" + kind, items=values)
        dpg.set_value("pref-" + kind, current)

    def preference_count(self, kind, value):
        catalog = self.session.catalog
        count = (
            catalog.location_assignment_count(value)
            if kind == "location"
            else catalog.value_assignment_count(kind, value)
        )
        dpg.set_value("pref-count-" + kind, f"{count} assigned copy/copies")

    def shop_logo(self, clear=False):
        from bookledger.resources import store_shop_logo, remove_obsolete_shop_logo

        old = self.session.config_store.get(("preferences", "shop_logo_path"), "")
        if clear:
            reference = ""
        else:
            path = choose_file(
                self.hwnd, self.session.paths.root, "Choose Shop Logo", IMAGE_FILTER
            )
            if not path:
                return
            stored = store_shop_logo(path, self.session.paths.assets)
            reference = stored.relative_to(self.session.paths.data.resolve()).as_posix()
        self.session.config_store.set(("preferences", "shop_logo_path"), reference)
        if old and old != reference:
            remove_obsolete_shop_logo(self.session.paths.data, old)
        self.refresh_shop_logo()
        self.notice(
            "Shop logo", "Default logo restored." if clear else "Shop logo updated."
        )

    def open_shop_link(self):
        url = normalize_shop_url(
            self.session.config_store.get(("preferences", "shop_url"), "")
        )
        if url:
            webbrowser.open(url, new=2)

    def apply_currency(self):
        destination = dpg.get_value("currency-select").split(" ", 1)[0]
        if destination == self.session.currency:
            return
        service = self.session.currency_service

        def apply(choice):
            if choice == "Keep existing amounts":
                service.set_currency(destination, convert=False)
                self.session.currency = service.current()
                self.show("Settings")
                self.settings_select(5)
            else:
                self.currency_preview(self.session.currency, destination)

        if not any(service.monetary_counts().values()):
            apply("Keep existing amounts")
            return
        self.notice(
            "Change Currency",
            "Convert stored prices, sale history and SRPs, or keep their numeric amounts in the new currency?",
            apply,
            choices=["Convert using current reference rate", "Keep existing amounts"],
        )

    def currency_preview(self, source, destination):
        service = self.session.currency_service

        def done(rate, error):
            if error:
                self.notice("Currency Conversion Failed", str(error))
                return
            counts = service.monetary_counts(source=source)
            message = (
                f"Source: {source}  Destination: {destination}\nRate: 1 {source} = {rate['rate']} {destination}\n"
                f"Observation date: {rate['rate_date']}  Source: {rate['source']}\n"
                f"{counts['asking_prices']} asking prices, {counts['sales']} sales (including voided), {counts['srps']} SRPs. "
                "A recovery backup will be created before conversion."
            )

            def convert():
                service.set_currency(
                    destination, convert=True, rate_info=rate, source=source
                )
                self.session.currency = service.current()
                self.show("Settings")
                self.settings_select(5)

            self.notice("Confirm Currency Conversion", message, convert)

        self._work(lambda: service.exchange_rates.get_rate(source, destination), done)

    def clear_log(self):
        if not self.session._logging_enabled:
            return

        def clear():
            session = self.session
            session.configure_logging(False)
            try:
                path = session.paths.log_file
                path.write_text("", encoding="utf-8")
                for index in range(1, 6):
                    Path(f"{path}.{index}").unlink(missing_ok=True)
            finally:
                session.configure_logging(True)
            self.notice("Diagnostic log", "Diagnostic log cleared.")

        self.notice(
            "Clear diagnostic log?",
            "Clear the activity log and rotated history?",
            clear,
        )

    def purge_data(self):
        def typed():
            self.notice(
                "Confirm Purge",
                "Type PURGE to permanently reset BookLedger data:",
                purge,
                typed="PURGE",
            )

        def purge():
            from bookledger.ui.desktop_session import DesktopSession

            session = self.session
            session.mobile_connection_service.stop()
            session.configure_logging(False)
            session._logging_enabled = False
            config_paths = {
                session.config_store.canonical_path,
                session.config_store.active_path,
            }
            if session.config_store.fallback_path:
                config_paths.add(session.config_store.fallback_path)
            session.lifecycle.purge(
                config_paths=config_paths, log_paths=(session.paths.log_file,)
            )
            session.paths.prepare()
            from bookledger.config_store import AppConfigStore

            store = AppConfigStore(
                session.paths.provider_config,
                None if session.isolated else session.paths.provider_config_fallback(),
            )
            store.set(("migration_state", "configuration_v1"), True)
            store.set(("migration_state", "google_books_legacy_checked"), True)
            self.session = DesktopSession(session.paths, isolated=session.isolated)
            self.catalog = self.session.catalog
            if self.session.mobile_enabled:
                self.session.mobile_connection_service.start()
            self.refresh_shop_logo()
            self.appearance = "Light"
            self.reset_colors()
            self.show("Dashboard")
            self.notice(
                "Data reset",
                "BookLedger data and settings were reset. Root-level backups were retained.",
            )

        self.notice(
            "Reset BookLedger Data?",
            "This permanently removes the library, photos, Trash, posters, settings, API credentials and log. Root-level backups are retained. Create a backup first if needed.",
            typed,
        )

    def currency_dialog(self):
        from bookledger.services.currency import SUPPORTED_CURRENCIES

        if dpg.does_item_exist("currency-dialog"):
            dpg.delete_item("currency-dialog")
        with self._dialog_window(
            tag="currency-dialog",
            label="Convert Currency",
            width=440,
            height=210,
        ):
            dpg.add_text("Convert all retained monetary records.")
            dpg.add_combo(
                list(SUPPORTED_CURRENCIES),
                label="From",
                tag="conversion-from",
                default_value=self.session.currency,
                width=280,
            )
            dpg.add_combo(
                list(SUPPORTED_CURRENCIES),
                label="To",
                tag="conversion-to",
                default_value=self.session.currency,
                width=280,
            )

            def preview():
                source = dpg.get_value("conversion-from")
                destination = dpg.get_value("conversion-to")
                if source == destination:
                    return
                dpg.delete_item("currency-dialog")
                if source != self.session.currency:
                    self.notice(
                        "Source Currency Differs",
                        f"Stored amounts will be treated as {source}, although the library is labeled {self.session.currency}. Continue?",
                        lambda: self.currency_preview(source, destination),
                    )
                else:
                    self.currency_preview(source, destination)

            with dpg.group(horizontal=True):
                dpg.add_button(label="Preview and Convert", callback=preview)
                dpg.add_button(
                    label="Cancel", callback=lambda: dpg.delete_item("currency-dialog")
                )

    def api_help(self, pid):
        content = {
            "google_books": (
                "Google Books",
                "An API key is optional for the current public metadata integration.",
                "https://developers.google.com/books/docs/v1/using",
            ),
            "bigbook": (
                "Bigbook",
                "An API key is required and stored locally in config.json.",
                "https://bigbookapi.com/docs/",
            ),
            "hardcover": (
                "Hardcover",
                "A personal API token is required. Keep it private.",
                "https://docs.hardcover.app/api/getting-started/",
            ),
        }
        name, message, url = content[pid]
        self.notice(
            name + " API Help",
            message + "\n\n" + url,
            lambda: webbrowser.open(url, new=2),
        )
