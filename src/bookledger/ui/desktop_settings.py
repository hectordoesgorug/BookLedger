"""Settings workspace laid out to match the established desktop panels."""

from contextlib import contextmanager
import time
import dearpygui.dearpygui as dpg

from bookledger.ui import dpg_catalog as cr
from bookledger.ui.desktop_presentation import ACCENTS
from bookledger.provider_registry import PROVIDER_REGISTRY
from bookledger.services.currency import SUPPORTED_CURRENCIES
from bookledger.services.isbn import normalize_isbn

TABS = (
    "Mobile App Setup",
    "Metadata Sources",
    "API Management",
    "Storage and Backup",
    "Poster Setup",
    "Preferences",
)


class DesktopSettings:
    @contextmanager
    def panel(self, height, width=-1, parent=0):
        with dpg.child_window(
            parent=parent, width=width, height=height, border=True
        ) as panel:
            dpg.bind_item_theme(panel, self.metric_theme)
            yield panel

    def settings(self):
        self.settings_order = list(self.session.provider_settings.order)
        self.settings_enabled = dict(self.session.provider_settings.enabled)
        for name in ("settings_tab_normal", "settings_tab_active"):
            old = getattr(self, name, None)
            if old and dpg.does_item_exist(old):
                dpg.delete_item(old)
        for name, active in (
            ("settings_tab_normal", False),
            ("settings_tab_active", True),
        ):
            with dpg.theme() as theme:
                with dpg.theme_component(dpg.mvButton):
                    dpg.add_theme_color(
                        dpg.mvThemeCol_Button, cr.SURFACE if active else cr.PAGE
                    )
                    dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, cr.SURFACE)
                    dpg.add_theme_color(
                        dpg.mvThemeCol_Text,
                        cr.rgb(
                            ACCENTS[self.session._accent_name][
                                2 if self.appearance == "Dark" else 1
                            ]
                        )
                        if active
                        else cr.TEXT,
                    )
                    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0)
            setattr(self, name, theme)
        with dpg.group(parent="body", horizontal=True, horizontal_spacing=0):
            for i, (label, width) in enumerate(zip(TABS, (110, 108, 106, 120, 82, 76))):
                dpg.add_button(
                    tag=f"settings-button-{i}",
                    label=label,
                    width=width,
                    height=29,
                    user_data=i,
                    callback=lambda s, a, u: self.settings_select(u),
                )
        dpg.add_child_window(
            tag="settings-content", parent="body", width=-1, height=-1, border=True
        )
        self.settings_select(0)
        dpg.set_value("count", "Ready")

    def settings_select(self, index):
        if not dpg.does_item_exist("settings-content"):
            return
        for i in range(len(TABS)):
            tag = f"settings-tab-{i}"
            if dpg.does_item_exist(tag):
                dpg.configure_item(tag, show=i == index)
            dpg.bind_item_theme(
                f"settings-button-{i}",
                self.settings_tab_active if i == index else self.settings_tab_normal,
            )
        self.settings_index = index
        tag = f"settings-tab-{index}"
        if not dpg.does_item_exist(tag):
            with dpg.group(parent="settings-content", tag=tag):
                if index == 0:
                    self.mobile_settings()
                elif index == 1:
                    self.metadata_settings()
                elif index == 2:
                    self.api_settings()
                elif index == 3:
                    self.storage_settings()
                elif index == 4:
                    dpg.add_group(tag="poster-preview")
                    self.poster_settings()
                else:
                    self.preferences()
        if index == 0:
            self.refresh_mobile_view(force=True)

    def metadata_settings(self):
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column(init_width_or_weight=1.5)
            dpg.add_table_column(init_width_or_weight=1.0)
            with dpg.table_row():
                with dpg.group():
                    with self.panel(412) as panel:
                        self.heading("Metadata Sources", panel)
                        dpg.add_text(
                            "Enabled sources are searched from top to bottom. Change a source's priority using its controls.",
                            wrap=540,
                        )
                        dpg.add_group(tag="provider-list")
                        self.provider_rows()
                        with dpg.group(horizontal=True):
                            dpg.bind_item_theme(
                                dpg.add_button(
                                    label="Save Metadata Sources",
                                    callback=self.provider_save,
                                ),
                                self.primary_theme,
                            )
                            dpg.add_button(
                                label="Restore Defaults",
                                callback=self.provider_defaults,
                            )
                        dpg.add_text(
                            f"Settings file: {self.session.config_store.active_path}",
                            wrap=540,
                        )
                        dpg.add_text("", tag="provider-result", wrap=540)
                    dpg.add_spacer(height=7)
                    with self.panel(143) as panel:
                        self.heading("Planned metadata integrations", panel)
                        for provider in ("ISBNdb", "WorldCat", "Goodreads"):
                            dpg.add_text(f"{provider} — planned; not integrated.")
                with self.panel(562) as panel:
                    self.heading("ISBN Lookup Test", panel)
                    dpg.add_text(
                        "Test one provider's metadata retrieval capability to diagnose missing metadata or provider failures.",
                        wrap=380,
                    )
                    names = [p.name for p in PROVIDER_REGISTRY if p.implemented]
                    dpg.add_combo(
                        names,
                        label="Provider",
                        tag="diag-provider",
                        default_value=names[0],
                        width=235,
                    )
                    dpg.add_input_text(label="ISBN", tag="diag-isbn", width=235)
                    dpg.add_spacer(height=7)
                    with self.panel(289) as panel2:
                        self.heading("Field Results", panel2)
                        with dpg.table(
                            header_row=False, policy=dpg.mvTable_SizingStretchProp
                        ):
                            dpg.add_table_column(init_width_or_weight=1)
                            dpg.add_table_column(init_width_or_weight=2)
                            for key, label in (
                                ("title", "Title"),
                                ("author", "Author"),
                                ("isbn", "ISBN"),
                                ("genre", "Genre"),
                                ("publisher", "Publisher"),
                                ("publication_year", "Year"),
                                ("edition", "Edition"),
                                ("page_count", "Pages"),
                                ("srp", "SRP"),
                                ("book_details", "Book Details"),
                            ):
                                with dpg.table_row():
                                    dpg.add_text(label + ":")
                                    dpg.add_text("—", tag="diag-field-" + key, wrap=240)
                    dpg.add_text("Overall Status   Ready", tag="diag-status")
                    dpg.add_text("Fetch Time       —", tag="diag-time")
                    with dpg.group(horizontal=True):
                        dpg.add_button(
                            label="Test",
                            tag="diag-run",
                            callback=self.run_provider_diagnostic,
                        )
                        dpg.add_button(
                            label="Clear", callback=self.clear_provider_diagnostic
                        )

    def run_provider_diagnostic(self):
        isbn = normalize_isbn(dpg.get_value("diag-isbn"))
        if not isbn:
            dpg.set_value("diag-status", "Overall Status   Enter an ISBN")
            return
        selected = dpg.get_value("diag-provider")
        descriptor = next(p for p in PROVIDER_REGISTRY if p.name == selected)
        credential = self.session._load_api_credentials().get(descriptor.id, "")
        started = time.monotonic()
        dpg.configure_item("diag-run", enabled=False)
        dpg.set_value("diag-status", "Overall Status   Looking up ISBN")

        def result(value, error):
            if not dpg.does_item_exist("diag-run"):
                return
            dpg.configure_item("diag-run", enabled=True)
            dpg.set_value(
                "diag-time", f"Fetch Time       {time.monotonic() - started:.2f}s"
            )
            dpg.set_value(
                "diag-status",
                "Overall Status   " + ("Lookup failed" if error else value.status),
            )
            if not error:
                for key in (
                    "title",
                    "author",
                    "isbn",
                    "genre",
                    "publisher",
                    "publication_year",
                    "edition",
                    "page_count",
                    "srp",
                    "book_details",
                ):
                    dpg.set_value(
                        "diag-field-" + key, str(value.values.get(key) or "—")
                    )

        self._work(lambda: descriptor.factory(credential).lookup(isbn), result)

    def clear_provider_diagnostic(self):
        dpg.set_value("diag-isbn", "")
        for key in (
            "title",
            "author",
            "isbn",
            "genre",
            "publisher",
            "publication_year",
            "edition",
            "page_count",
            "srp",
            "book_details",
        ):
            dpg.set_value("diag-field-" + key, "—")
        dpg.set_value("diag-status", "Overall Status   Ready")
        dpg.set_value("diag-time", "Fetch Time       —")

    def api_settings(self):
        credentials = self.session._load_api_credentials()
        for pid, name, description, field in (
            (
                "google_books",
                "Google Books",
                "An API key is optional and identifies BookLedger for public metadata lookups.",
                "Google Books API key",
            ),
            (
                "bigbook",
                "Bigbook",
                "An API key is required to search Bigbook by ISBN and retrieve verified book metadata.",
                "Bigbook API key",
            ),
            (
                "hardcover",
                "Hardcover",
                "A personal API token is required. Keep it private; it grants access to your Hardcover account.",
                "Hardcover API token",
            ),
        ):
            with self.panel(147) as panel:
                self.heading(name, panel)
                dpg.add_text(description, wrap=900)
                with dpg.group(horizontal=True):
                    dpg.add_text(field)
                    dpg.add_spacer(width=max(0, 136 - dpg.get_text_size(field)[0] - 8))
                    from bookledger.ui.dpg_window import client_size

                    workspace = (
                        client_size(self.hwnd)[0] - (86 if self.collapsed else 228) - 18
                    )
                    dpg.add_input_text(
                        tag="api-" + pid,
                        password=True,
                        width=max(200, workspace - 515),
                        default_value=credentials.get(pid, ""),
                    )
                    dpg.add_button(
                        label="Show",
                        user_data=pid,
                        callback=lambda s, a, u: self.toggle_api_visibility(u, s),
                    )
                    for action in ("Test Lookup", "Save", "Remove"):
                        dpg.add_button(
                            label=action,
                            user_data=(pid, action),
                            callback=lambda s, a, u: self.api_action(*u),
                        )
                    dpg.add_button(
                        label="?",
                        user_data=pid,
                        callback=lambda s, a, u: self.api_help(u),
                    )
                dpg.add_text(
                    "Saved credential."
                    if credentials.get(pid)
                    else "No saved credential."
                )
            dpg.add_spacer(height=7)

    def toggle_api_visibility(self, pid, sender):
        password = not dpg.get_item_configuration("api-" + pid)["password"]
        dpg.configure_item("api-" + pid, password=password)
        dpg.configure_item(sender, label="Show" if password else "Hide")

    def storage_settings(self):
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
            for _ in range(3):
                dpg.add_table_column()
            with dpg.table_row():
                for heading, items in (
                    (
                        "Backup and verification",
                        (
                            ("Back Up Now", "create_backup"),
                            ("Restore Backup...", "restore_backup"),
                            ("Export to CSV...", "export_inventory_csv"),
                            ("Verify Database", "verify_database"),
                        ),
                    ),
                    (
                        "Copy and storage recovery",
                        (
                            ("Undo Delete", "restore_latest"),
                            ("Retry Recovery", "retry_storage_recovery"),
                            ("Clear Trash...", "clear_trash"),
                            ("Purge Data...", "purge_data"),
                        ),
                    ),
                    (
                        "Diagnostic log",
                        (("View Log", "view_log"), ("Clear Log...", "clear_log")),
                    ),
                ):
                    with self.panel(185) as panel:
                        self.heading(heading, panel)
                        for label, method in items:
                            dpg.add_button(
                                label=label,
                                width=-1,
                                user_data=method,
                                callback=lambda s, a, u: self.settings_action(3, u),
                            )
                        if heading == "Diagnostic log":
                            dpg.add_checkbox(
                                label="Enable Logging",
                                default_value=self.session._logging_enabled,
                                callback=self.logging_changed,
                            )
                            dpg.add_text(
                                "Logging is on."
                                if self.session._logging_enabled
                                else "Logging is off.",
                                tag="logging-state",
                            )

    def preferences(self):
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
            dpg.add_table_column()
            dpg.add_table_column()
            for kinds, height in (
                (("genre", "format"), 270),
                (("location", "Customize"), 335),
            ):
                with dpg.table_row():
                    for kind in kinds:
                        with self.panel(height) as panel:
                            self.heading(kind.title(), panel)
                            if kind == "Customize":
                                dpg.add_text("Appearance")
                                dpg.add_radio_button(
                                    ["Light", "Dark"],
                                    horizontal=True,
                                    default_value=self.appearance,
                                    callback=self.theme_changed,
                                )
                                dpg.add_text("Accent color")
                                dpg.add_radio_button(
                                    list(ACCENTS),
                                    horizontal=True,
                                    default_value=self.session._accent_name,
                                    callback=self.accent_changed,
                                )
                                with dpg.table(
                                    header_row=False,
                                    policy=dpg.mvTable_SizingStretchSame,
                                ):
                                    dpg.add_table_column()
                                    dpg.add_table_column()
                                    with dpg.table_row():
                                        dpg.add_button(
                                            label="Change Logo",
                                            width=-1,
                                            callback=lambda: self.settings_action(
                                                5, "_change_shop_logo"
                                            ),
                                        )
                                        dpg.add_button(
                                            label="Clear Logo",
                                            width=-1,
                                            callback=lambda: self.settings_action(
                                                5, "_clear_shop_logo"
                                            ),
                                        )
                                    with dpg.table_row():
                                        dpg.add_button(
                                            label="Add Logo Link",
                                            width=-1,
                                            callback=self.save_logo_link,
                                        )
                                        dpg.add_button(
                                            label="Clear Logo Link",
                                            width=-1,
                                            callback=lambda: self.settings_action(
                                                5, "_clear_shop_url"
                                            ),
                                        )
                                dpg.add_input_text(
                                    tag="logo-link",
                                    width=-1,
                                    default_value=str(
                                        self.session.config_store.get(
                                            ("preferences", "shop_url"), ""
                                        )
                                        or ""
                                    ),
                                )
                                dpg.add_separator()
                                dpg.add_combo(
                                    list(SUPPORTED_CURRENCIES),
                                    label="Currency",
                                    default_value=self.session.currency,
                                    tag="currency-select",
                                    width=265,
                                )
                                with dpg.table(
                                    header_row=False,
                                    policy=dpg.mvTable_SizingStretchSame,
                                ):
                                    dpg.add_table_column()
                                    dpg.add_table_column()
                                    with dpg.table_row():
                                        dpg.add_button(
                                            label="Apply Currency",
                                            width=-1,
                                            callback=self.apply_currency,
                                        )
                                        dpg.add_button(
                                            label="Convert Currency...",
                                            width=-1,
                                            callback=self.currency_dialog,
                                        )
                            else:
                                with dpg.child_window(
                                    width=-1,
                                    height=height - 100,
                                    border=False,
                                    tag="pref-list-" + kind,
                                ):
                                    self.preference_rows(kind)
                                with dpg.group(horizontal=True):
                                    dpg.add_input_text(
                                        tag="pref-new-" + kind, width=-78
                                    )
                                    dpg.add_button(
                                        label="Add New",
                                        callback=lambda s, a, u: self.preference_add(u),
                                        user_data=kind,
                                    )

    def preference_rows(self, kind):
        catalog = self.session.catalog
        values = getattr(
            catalog, "list_" + ("locations" if kind == "location" else kind + "s")
        )()
        dpg.delete_item("pref-list-" + kind, children_only=True)
        with dpg.table(
            parent="pref-list-" + kind,
            header_row=False,
            policy=dpg.mvTable_SizingFixedFit,
        ):
            for width in (145, 66, 66, 30, 30):
                dpg.add_table_column(width_fixed=True, init_width_or_weight=width)
            for value in values:
                with dpg.table_row():
                    dpg.add_text(value)
                    dpg.add_button(
                        label="Rename",
                        width=60,
                        callback=lambda s, a, u: self.preference_prompt(*u),
                        user_data=(kind, "Rename", value),
                    )
                    dpg.add_button(
                        label="Delete",
                        width=60,
                        callback=lambda s, a, u: self.preference_prompt(*u),
                        user_data=(kind, "Delete", value),
                        enabled=not (kind == "location" and value == "Not Specified"),
                    )
                    dpg.add_button(
                        label="↑",
                        width=25,
                        callback=lambda s, a, u: self.move_preference(*u),
                        user_data=(kind, value, -1),
                    )
                    dpg.add_button(
                        label="↓",
                        width=25,
                        callback=lambda s, a, u: self.move_preference(*u),
                        user_data=(kind, value, 1),
                    )

    def preference_add(self, kind):
        try:
            getattr(self.session.catalog, "add_" + kind)(
                dpg.get_value("pref-new-" + kind)
            )
            dpg.set_value("pref-new-" + kind, "")
            self.preference_rows(kind)
        except Exception as exc:
            self.notice("Invalid value", str(exc))

    def move_preference(self, kind, value, direction):
        catalog = self.session.catalog
        values = list(
            getattr(
                catalog, "list_" + ("locations" if kind == "location" else kind + "s")
            )()
        )
        index = values.index(value)
        target = index + direction
        if not 0 <= target < len(values):
            return
        if kind == "location" and (
            value == "Not Specified" or values[target] == "Not Specified"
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
        self.preference_rows(kind)
