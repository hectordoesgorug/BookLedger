import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from pathlib import Path
from types import SimpleNamespace
from PIL import Image, ImageDraw, ImageOps
import pytest

from bookledger import app as app_module
from bookledger.app import ABOUT_GUIDE_PAGES, CATALOG_CARD_WIDTH, NAVIGATION_ITEMS, NAVIGATION_TOOLTIPS, BookLedgerApp
from bookledger.config_store import AppConfigStore
from bookledger.ui.catalog_text import truncate_to_two_lines
from bookledger.ui.catalog_view import CatalogViewport


class FakeTree:
    def __init__(self, clicked="17", selected=("17",)):
        self.clicked = clicked
        self.selected = selected

    def winfo_exists(self):
        return True

    def identify_row(self, _y):
        return self.clicked

    def selection(self):
        return self.selected

    def selection_set(self, item):
        self.selected = (item,)

    def focus(self, item):
        self.focused = item


@pytest.mark.parametrize("outcome", [True, False, OSError("No browser")])
def test_github_link_uses_official_repository_and_reports_browser_failures(monkeypatch, outcome):
    calls, messages = [], []
    subject = SimpleNamespace(status_var=SimpleNamespace(set=messages.append))

    def open_browser(url, *, new):
        calls.append((url, new))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(app_module.webbrowser, "open", open_browser)
    assert BookLedgerApp._open_github(subject) is (outcome is True)
    assert calls == [("https://github.com/hectordoesgorug/BookLedger", 2)]
    assert bool(messages) is (outcome is not True)


def test_workspace_clear_drops_tree_reference_before_destroying_children():
    class Child:
        def destroy(self):
            assert subject.tree is None

    subject = SimpleNamespace(tree=FakeTree(), workspace=SimpleNamespace(winfo_children=lambda: [Child()]))
    BookLedgerApp._clear_workspace(subject)
    assert subject.tree is None


def test_legacy_sales_page_name_resolves_to_sale_history():
    captured = {}
    subject = SimpleNamespace(
        current_page=None,
        page_title=SimpleNamespace(configure=lambda **options: captured.update(options)),
        _clear_workspace=lambda: None,
        _build_sales=lambda: captured.setdefault("built", True),
    )

    BookLedgerApp.show_page(subject, "Sales")

    assert subject.current_page == "Sale History"
    assert captured == {"text": "Sale History", "built": True}


@pytest.mark.parametrize(
    ("choice", "expected"),
    ((True, "convert"), (False, "reinterpret"), (None, "cancel")),
)
def test_currency_change_confirmation_routes_yes_no_and_cancel(choice, expected, monkeypatch):
    class Value:
        def __init__(self, value):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    actions = []
    subject = SimpleNamespace(
        currency="PHP",
        currency_var=Value("USD ($)"),
        currency_service=SimpleNamespace(monetary_counts=lambda: {"asking_prices": 1, "sales": 0, "srps": 0}),
        _preview_and_convert=lambda source, destination: actions.append(("convert", source, destination)),
        _commit_currency_change=lambda destination, *, convert: actions.append(("reinterpret" if not convert else "convert", destination)),
    )
    monkeypatch.setattr(app_module.messagebox, "askyesnocancel", lambda *_args, **_kwargs: choice)

    BookLedgerApp._apply_currency_selection(subject)

    if expected == "cancel":
        assert actions == []
        assert subject.currency_var.get() == "PHP (₱)"
    elif expected == "convert":
        assert actions == [("convert", "PHP", "USD")]
    else:
        assert actions == [("reinterpret", "USD")]


def test_about_navigation_opens_the_about_guide():
    captured = {}
    subject = SimpleNamespace(
        current_page=None,
        page_title=SimpleNamespace(configure=lambda **options: captured.update(options)),
        _clear_workspace=lambda: None,
        _build_about_page=lambda: captured.setdefault("built", True),
    )

    BookLedgerApp.show_page(subject, "About")

    assert subject.current_page == "About"
    assert captured == {"text": "About", "built": True}


def test_update_navigation_opens_embedded_workspace_page():
    captured = {}
    subject = SimpleNamespace(
        current_page=None,
        page_title=SimpleNamespace(configure=lambda **options: captured.update(options)),
        _clear_workspace=lambda: None,
        _build_update_page=lambda: captured.setdefault("built", True),
    )

    BookLedgerApp.show_page(subject, "Update")

    assert subject.current_page == "Update"
    assert captured == {"text": "Update", "built": True}


def test_update_navigation_follows_about_and_uses_update_icon():
    labels = [item[0] for item in NAVIGATION_ITEMS]
    assert labels[labels.index("About") + 1] == "Update"
    assert NAVIGATION_ITEMS[labels.index("Update")][1] == "icon-update.svg"


def test_update_page_is_mounted_in_the_main_workspace(monkeypatch):
    captured = {}

    class Page:
        def __init__(self, parent):
            captured["parent"] = parent

        def pack(self, **options):
            captured["pack"] = options

    monkeypatch.setattr(app_module, "UpdatePage", Page)
    workspace = object()
    BookLedgerApp._build_update_page(SimpleNamespace(workspace=workspace))

    assert captured == {"parent": workspace, "pack": {"fill": "both", "expand": True}}


def _about_guide_text():
    parts = []
    for _icon, heading, blocks in ABOUT_GUIDE_PAGES:
        parts.append(heading)
        for kind, label, content in blocks:
            if kind in {"steps", "bullets"}:
                parts.extend(" ".join(item) for item in content)
            else:
                parts.extend((label or "", content))
    return "\n".join(parts)


def test_about_guide_has_ten_practical_pages_and_verified_workflows():
    text = _about_guide_text()
    assert [page[1] for page in ABOUT_GUIDE_PAGES] == [
        "About BookLedger", "Adding books", "Catalog and Inventory", "Sales and reports",
        "Settings and customization", "Metadata and ISBN lookup", "Backup and restore",
        "Statuses and messages", "Mobile companion", "Data and moving between computers",
    ]
    for phrase in (
        "Bibliographic record", "physical copy", "Look Up ISBN", "Choose Photo",
        "Sale History", "Not Specified", "shop logo", "Open Library", "Google Books",
        "Archive.org", "Booktopia", "Bigbook", "Hardcover", "ISBN Lookup Test", "API Management",
        "Back Up Now", "Restore Backup", "does not merge", "USB drive", "not encrypted",
        "Not Paired", "Paired - Connected", "Paired - Not Connected", "Receiving", "colors vary",
        "Partially retrieved", "No matching ISBN record", "could not be confirmed",
        "Metadata unavailable", "Provider and field details", "3 seconds or less",
        "Scan its QR code", "local IPv4 address", "Single Entry", "Bulk Entry",
        "No ISBN", "Retake", "hold Queue", "one Add Book form at a time",
        "reconnect and retry", "Pairing rejected", "Desktop unavailable", "trusted local network",
        "Starting local service", "Ready for pairing", "Service inactive", "Reconnect now",
        "local firewall", "session queue", "connection traffic uses unencrypted HTTP",
    ):
        assert phrase.casefold() in text.casefold()
    assert "→" not in text


def test_about_manual_renderer_numbers_steps_and_applies_semantic_tags():
    class Capture:
        def __init__(self):
            self.parts = []

        def insert(self, _where, text, tags=()):
            self.parts.append((text, tags))

    capture = Capture()
    BookLedgerApp._insert_about_manual_block(capture, ABOUT_GUIDE_PAGES[1][2][1])
    BookLedgerApp._insert_about_manual_block(capture, ABOUT_GUIDE_PAGES[6][2][2])
    assert any(text.startswith("1.") for text, _tags in capture.parts)
    assert any("strong" in tags for _text, tags in capture.parts if isinstance(tags, tuple))
    assert any("warning" in (tags if isinstance(tags, tuple) else (tags,)) for _text, tags in capture.parts)


def test_about_manual_uses_all_navigation_icons_and_clamps_page_navigation():
    class Widget:
        def __init__(self):
            self.options = {}

        def configure(self, **options):
            self.options.update(options)

    text = Widget()
    subject = SimpleNamespace(
        about_page_index=0,
        about_icon_label=Widget(), about_heading_label=Widget(), about_page_count=Widget(),
        about_text=SimpleNamespace(
            configure=lambda **_options: None, delete=lambda *_args: None,
            insert=lambda *_args: None,
        ),
        about_back_button=Widget(), about_next_button=Widget(),
        _nav_image_sets={"Dashboard": ("dashboard-icon",)},
    )

    BookLedgerApp._show_about_manual_page(subject, -1)
    assert subject.about_page_index == 0
    assert subject.about_back_button.options["state"] == "disabled"
    assert subject.about_next_button.options["state"] == "normal"
    assert subject.about_icon_label.options["image"] == "dashboard-icon"

    BookLedgerApp._show_about_manual_page(subject, len(ABOUT_GUIDE_PAGES) + 4)
    assert subject.about_page_index == len(ABOUT_GUIDE_PAGES) - 1
    assert subject.about_next_button.options["state"] == "disabled"


def test_sidebar_footer_keeps_shop_logo_above_status_and_version():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk widget geometry tests require a display: {exc}")
    try:
        footer = ttk.Frame(root)
        footer.pack()
        subject = SimpleNamespace(
            _refresh_brand_logo=lambda: None,
            _update_mobile_connection_indicator=lambda: None,
            _open_shop_link=lambda: None,
        )
        BookLedgerApp._build_sidebar_footer(subject, footer)
        root.update()
        children = footer.winfo_children()
        assert len(children) == 2
        assert children[0] is subject.brand_logo_label
        assert children[1] is subject.mobile_connection_status_label
        assert subject.mobile_connection_status_label.winfo_rooty() > subject.brand_logo_label.winfo_rooty()
    finally:
        root.destroy()


@pytest.mark.parametrize("theme", ["clam", "flatly", "bootstrap-light", "bootstrap-dark"])
@pytest.mark.parametrize("geometry, scaling", [("1000x650+0+0", 4 / 3), ("960x700+0+0", 4 / 3), ("1920x1080+0+0", 8 / 3)])
def test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size(geometry, scaling, theme):
    previous_root = tk._default_root
    try:
        # Keep process-wide DPI awareness unchanged for later native Tk tests.
        root = app_module._WindowBase(themename="flatly", hdpi=False)
    except tk.TclError as exc:
        # Style initialization can fail after Tk has registered a live default
        # root. Its interpreter would own subsequent tests' implicit PhotoImages.
        partial = tk._default_root
        if partial is not previous_root and isinstance(partial, app_module._WindowBase):
            partial.destroy()
        pytest.skip(f"Tk widget geometry tests require a display: {exc}")
    original_scaling = root.tk.call("tk", "scaling")
    try:
        root.geometry(geometry)
        root.tk.call("tk", "scaling", scaling)
        root.theme_style = root.style
        app_module.apply_theme_to_style(root.theme_style, theme)
        github_activations = []
        root.show_page = lambda *_args: None
        root._open_shop_link = lambda: None
        root._open_github = lambda: github_activations.append(True)
        root._animate_navigation_button = lambda *_args: None
        root._show_hover_tooltip = lambda *_args: None
        root._hide_hover_tooltip = lambda *_args: None
        root._bind_status_color = lambda *_args: None
        root._build_sidebar_footer = lambda footer: BookLedgerApp._build_sidebar_footer(root, footer)
        root._theme_startup_warning = ""

        def refresh_logo():
            root._brand_image = tk.PhotoImage(master=root, width=176, height=66)
            root.brand_logo_label.configure(image=root._brand_image)

        root._refresh_brand_logo = refresh_logo
        root._update_mobile_connection_indicator = lambda: root.mobile_connection_status_var.set("● Not paired")
        BookLedgerApp._configure_style(root)
        BookLedgerApp._build_shell(root)
        root.update()

        footer = root.brand_logo_label.master
        sidebar_bottom = root.sidebar.winfo_rooty() + root.sidebar.winfo_height()
        footer_bottom = footer.winfo_rooty() + footer.winfo_height()
        assert footer_bottom <= sidebar_bottom
        assert root.nav_buttons["About"].winfo_rooty() + root.nav_buttons["About"].winfo_height() <= root.brand_logo_label.winfo_rooty()
        assert root.brand_logo_label.winfo_rooty() < root.mobile_connection_status_label.winfo_rooty()
        assert root.mobile_connection_status_label.winfo_rooty() + root.mobile_connection_status_label.winfo_height() <= sidebar_bottom
        assert len(root.nav_buttons) == len(NAVIGATION_ITEMS)
        assert list(root.nav_buttons) == [name for name, _icon, _fallback in NAVIGATION_ITEMS]
        root.current_page = "Inventory"
        BookLedgerApp._update_active_navigation(root)
        assert root.nav_buttons["Inventory"].cget("style") == "SidebarActive.TButton"
        assert root.nav_buttons["Catalog"].cget("style") == "Sidebar.TButton"
        assert root.theme_style.lookup("SidebarActive.TButton", "background") != root.theme_style.lookup("Sidebar.TButton", "background")
        assert root.page_title.winfo_rootx() + root.page_title.winfo_width() <= root.search_entry.winfo_rootx()
        for name, button in root.nav_buttons.items():
            text_width = tkfont.Font(root=root, font=root.theme_style.lookup(button.cget("style"), "font")).measure(name)
            assert text_width + app_module.NAV_ICON_FRAME_SIZE + 24 <= button.winfo_width()
        assert "Visit GitHub" not in [child.cget("text") for child in root.sidebar.winfo_children() if "text" in child.keys()]
        assert root.application_banner_button.cget("takefocus") != "0"
        assert root.application_banner_button.winfo_ismapped()
        assert root.application_banner_button.cget("image")
        assert (root._application_banner_image.width(), root._application_banner_image.height()) == (186, 62)
        assert root.nav_buttons["Update"].winfo_rooty() >= root.nav_buttons["About"].winfo_rooty() + root.nav_buttons["About"].winfo_height()
        assert root.nav_buttons["Update"].winfo_rooty() + root.nav_buttons["Update"].winfo_height() <= root.brand_logo_label.winfo_rooty()
        root.application_banner_button.focus_force()
        root.application_banner_button.event_generate("<KeyPress-Return>")
        root.update()
        root.application_banner_button.event_generate("<KeyPress-space>")
        root.update()
        assert github_activations == [True, True]
        root.status_var.set("Long status " * 100)
        ttk.Frame(root.workspace, height=1000).pack(fill="both", expand=True)
        root.update()
        version = root.version_label
        assert version.winfo_ismapped() and root.status_label.winfo_ismapped()
        assert version.cget("text").startswith("Version ")
        assert version.winfo_rootx() + version.winfo_width() <= root.winfo_rootx() + root.winfo_width()
        assert root.status_label.winfo_rootx() + root.status_label.winfo_width() <= version.winfo_rootx()
        assert version.winfo_rooty() + version.winfo_height() <= root.winfo_rooty() + root.winfo_height()
    finally:
        root.tk.call("tk", "scaling", original_scaling)
        root.destroy()


def test_about_footer_stays_visible_and_centers_navigation_at_normal_window_size():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk widget geometry tests require a display: {exc}")
    try:
        root.geometry("1000x650+0+0")
        workspace = ttk.Frame(root)
        workspace.pack(fill="both", expand=True)
        subject = SimpleNamespace(
            workspace=workspace,
            status_var=tk.StringVar(root),
            about_page_index=0,
            _nav_image_sets={},
            _mousewheel_router=None,
        )
        subject._show_about_manual_page = lambda index: BookLedgerApp._show_about_manual_page(subject, index)
        BookLedgerApp._build_about_page(subject)
        root.update()
        navigation = subject.about_back_button.master
        center = navigation.winfo_rootx() + navigation.winfo_width() / 2
        workspace_center = workspace.winfo_rootx() + workspace.winfo_width() / 2
        assert abs(center - workspace_center) <= 2
        bottom = workspace.winfo_rooty() + workspace.winfo_height()
        assert subject.about_back_button.winfo_rooty() + subject.about_back_button.winfo_height() <= bottom
        assert subject.about_next_button.winfo_rooty() + subject.about_next_button.winfo_height() <= bottom
        assert subject.about_page_count.cget("text") == "1 of 10"
        assert {"strong", "warning", "note"}.issubset(set(subject.about_text.tag_names()))
        subject._show_about_manual_page(9)
        assert subject.about_next_button.instate(["disabled"])
    finally:
        root.destroy()


def test_api_management_fields_and_buttons_share_aligned_columns():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk widget geometry tests require a display: {exc}")
    try:
        root.geometry("1000x650+0+0")
        parent = ttk.Frame(root, padding=8)
        parent.pack(fill="both", expand=True)
        subject = SimpleNamespace(
            _load_api_credentials=lambda: {},
            _bind_status_color=lambda *_args: None,
            _configuration_warnings=[],
            provider_settings_store=SimpleNamespace(warning=None),
            _show_hover_tooltip=lambda *_args: None,
            _hide_hover_tooltip=lambda *_args: None,
            _save_google_books_key=lambda: None,
            _remove_google_books_key=lambda: None,
            _test_google_books_lookup=lambda: None,
            _save_provider_credential=lambda *_args: None,
            _remove_provider_credential=lambda *_args: None,
            _test_provider_credential=lambda *_args: None,
            _show_api_help=lambda *_args: None,
        )
        BookLedgerApp._build_api_management(subject, parent)
        root.update_idletasks()
        assert len(subject._api_credential_entries) == 3
        entries = tuple(subject._api_credential_entries.values())
        assert len({entry.winfo_rootx() for entry in entries}) == 1
        assert len({entry.winfo_width() for entry in entries}) == 1
        sections = [outer.winfo_children()[1] for outer in parent.winfo_children()]
        row_positions = []
        row_widths = []
        for section in sections:
            widgets = {int(widget.grid_info()["column"]): widget for widget in section.grid_slaves(row=1)}
            row_positions.append(tuple(widgets[column].winfo_rootx() for column in range(2, 7)))
            row_widths.append(tuple(widgets[column].winfo_width() for column in range(2, 7)))
        assert len(set(row_positions)) == 1
        assert len(set(row_widths)) == 1
    finally:
        root.destroy()


def test_every_navigation_button_has_a_tooltip():
    assert {name for name, _icon, _fallback in NAVIGATION_ITEMS} == set(NAVIGATION_TOOLTIPS)


def test_double_click_uses_the_matching_active_tree_row():
    opened = []
    tree = FakeTree(clicked="17", selected=("17",))
    subject = SimpleNamespace(tree=tree, open_selected_edit=opened.append)
    event = SimpleNamespace(widget=tree, y=42)

    result = BookLedgerApp._on_tree_double_click(subject, event)

    assert result == "break"
    assert opened == [17]


def test_double_click_rejects_stale_tree_or_mismatched_selection():
    opened = []
    old_tree = FakeTree()
    subject = SimpleNamespace(tree=FakeTree(), open_selected_edit=opened.append)
    assert BookLedgerApp._on_tree_double_click(subject, SimpleNamespace(widget=old_tree, y=42)) == "break"

    mismatched_tree = FakeTree(clicked="17", selected=("18",))
    subject.tree = mismatched_tree
    assert BookLedgerApp._on_tree_double_click(subject, SimpleNamespace(widget=mismatched_tree, y=42)) == "break"
    assert opened == []


def test_physical_copy_label_uses_catalog_ordinal_and_full_record_count():
    assert BookLedgerApp._physical_copy_label({"copy_id": 41, "display_copy_number": 1, "display_copy_count": 3}) == "Copy 1 of 3"
    assert BookLedgerApp._physical_copy_label({"copy_id": 42, "display_copy_number": 2, "display_copy_count": 3}) == "Copy 2 of 3"
    assert BookLedgerApp._physical_copy_label({"copy_id": 43, "copy_number": 4}) == "Copy 4"


def test_inventory_rows_include_physical_copy_number():
    class InventoryTree:
        def __init__(self):
            self.rows = []

        def winfo_exists(self):
            return True

        def get_children(self):
            return tuple(iid for iid, _values in self.rows)

        def delete(self, *_items):
            self.rows.clear()

        def insert(self, _parent, _index, *, iid, values, tags=()):
            self.rows.append((iid, values, tags))

    records = [
        {"copy_id": 41, "copy_code": "BL-000041", "copy_number": 1, "title": "Shared Title", "subtitle": "Inventory subtitle", "author": "Author", "genre": "Science", "format": "Paperback", "condition": "Good", "location": "Shelf", "display_price_minor": 10000, "status": "Available"},
        {"copy_id": 42, "copy_code": "BL-000042", "copy_number": 2, "title": "Shared Title", "author": "Author", "genre": "History", "format": "Paperback", "condition": "Good", "location": "Shelf", "display_price_minor": 10000, "status": "Available"},
    ]
    subject = SimpleNamespace(
        catalog=SimpleNamespace(list_copies=lambda *_args: records),
        global_search=SimpleNamespace(get=lambda: ""), status_filter=SimpleNamespace(get=lambda: "All"),
        genre_filter=SimpleNamespace(get=lambda: "All"), condition_filter=SimpleNamespace(get=lambda: "All"),
        location_filter=SimpleNamespace(get=lambda: "All"), _catalog_inventory=True,
        _inventory_sort_column="title", _inventory_sort_reverse=False, tree=InventoryTree(),
        _inventory_status_tags={"Available": "inventory_status_available"},
        _sold_last_sort=BookLedgerApp._sold_last_sort, money=BookLedgerApp.money,
        status_var=SimpleNamespace(set=lambda _text: None),
    )

    BookLedgerApp._populate_catalog(subject)

    assert [entry[1][1] for entry in subject.tree.rows] == [1, 2]
    assert [entry[1][2] for entry in subject.tree.rows] == [
        "Shared Title: Inventory subtitle", "Shared Title"
    ]
    assert [entry[1][4] for entry in subject.tree.rows] == ["Science", "History"]
    assert all(entry[2] == ("inventory_status_available",) for entry in subject.tree.rows)


@pytest.mark.parametrize("subtitle", ["A separate subtitle", None])
def test_copy_details_show_title_and_populated_subtitle_as_separate_fields(monkeypatch, subtitle):
    text_widgets = []

    class Widget:
        def __init__(self, *_args, **_kwargs):
            self.contents = ""

        def pack(self, **_kwargs):
            return self

        def title(self, _value):
            pass

        def transient(self, _parent):
            pass

        def geometry(self, _value):
            pass

        def cget(self, _key):
            return "white"

        def configure(self, **_options):
            pass

        def tag_configure(self, _tag, **_options):
            pass

        def insert(self, _where, value, *_tags):
            self.contents += value

        def yview(self, *_args):
            pass

        def set(self, *_args):
            pass

        def destroy(self):
            pass

    class TextWidget(Widget):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            text_widgets.append(self)

    monkeypatch.setattr(app_module.tk, "Toplevel", Widget)
    monkeypatch.setattr(app_module, "text_colors", lambda _dialog: {})
    monkeypatch.setattr(app_module.tk, "Text", TextWidget)
    monkeypatch.setattr(app_module.ttk, "Frame", Widget)
    monkeypatch.setattr(app_module.ttk, "Label", Widget)
    monkeypatch.setattr(app_module.ttk, "Scrollbar", Widget)
    monkeypatch.setattr(app_module.ttk, "Button", Widget)
    row = {
        "copy_code": "BL-000007", "title": "Main title", "subtitle": subtitle,
        "copy_id": 7, "copy_number": 1, "display_price_minor": 100,
    }
    subject = SimpleNamespace(
        _page_bg="white", _accent="teal", theme_style=SimpleNamespace(theme_use=lambda: "clam"),
        catalog=SimpleNamespace(get_copy_details=lambda _copy_id: row),
        money=lambda value: str(value),
        _physical_copy_label=lambda _row: "Copy 1",
        _sale_history_text=lambda _history: "",
    )

    BookLedgerApp.open_copy_details(subject, 7)

    rendered = text_widgets[0].contents
    assert "Title: Main title\n\n" in rendered
    if subtitle:
        assert f"Subtitle: {subtitle}\n\n" in rendered
    else:
        assert "Subtitle:" not in rendered


def test_catalog_sort_rows_cover_fields_directions_and_deterministic_ties():
    rows = [
        {"copy_id": 10, "title": "beta", "subtitle": "A subtitle", "display_price_minor": 1200},
        {"copy_id": 2, "title": "Alpha", "subtitle": "Z subtitle", "display_price_minor": 500},
        {"copy_id": 3, "title": "alpha", "subtitle": "Y subtitle", "display_price_minor": 500},
        {"copy_id": 1, "title": "Gamma", "subtitle": "A subtitle", "display_price_minor": 2500},
    ]

    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Title")] == [2, 3, 10, 1]
    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Title", True)] == [1, 10, 3, 2]
    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Copy ID")] == [1, 2, 3, 10]
    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Copy ID", True)] == [10, 3, 2, 1]
    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Price")] == [2, 3, 10, 1]
    assert [row["copy_id"] for row in BookLedgerApp._catalog_sort_rows(rows, "Price", True)] == [1, 10, 3, 2]
    assert BookLedgerApp._catalog_sort_rows([], "Title") == []
    assert BookLedgerApp._catalog_sort_rows(rows[:1], "Price") == rows[:1]


def test_catalog_sort_controls_toggle_and_keep_filters_on_refresh():
    class Value:
        def __init__(self, value):
            self.value = value

        def get(self):
            return self.value

    class Button:
        def configure(self, **options):
            self.options = options

    rows = [
        {"copy_id": 8, "title": "Later", "display_price_minor": 200, "status": "Available"},
        {"copy_id": 2, "title": "Earlier", "display_price_minor": 100, "status": "Available"},
    ]
    filter_calls = []
    rendered = []

    def list_copies(*filters):
        filter_calls.append(filters)
        return rows

    subject = SimpleNamespace(
        catalog_sort=Value("Price"),
        catalog_sort_direction_button=Button(),
        _catalog_sort_descending=False,
        catalog=SimpleNamespace(list_copies=list_copies),
        global_search=Value("query"), status_filter=Value("Available"),
        genre_filter=Value("Science"), condition_filter=Value("Good"),
        location_filter=Value("Shelf A"), _catalog_inventory=False,
        _sort_catalog_rows=lambda values: BookLedgerApp._catalog_sort_rows(
            values, subject.catalog_sort.get(), subject._catalog_sort_descending
        ),
        _render_catalog_cards=lambda values: rendered.append([row["copy_id"] for row in values]),
        status_var=SimpleNamespace(set=lambda _text: None),
        _populate_catalog=lambda: BookLedgerApp._populate_catalog(subject),
    )

    BookLedgerApp._catalog_sort_changed(subject)
    assert subject._catalog_sort_value == "Price"
    assert rendered[-1] == [2, 8]
    BookLedgerApp._toggle_catalog_sort_direction(subject)
    assert subject._catalog_sort_descending is True
    assert subject.catalog_sort_direction_button.options == {"text": "↓"}
    assert rendered[-1] == [8, 2]

    rows.append({"copy_id": 11, "title": "New", "display_price_minor": 50, "status": "Available"})
    rows[0]["display_price_minor"] = 25
    BookLedgerApp._populate_catalog(subject)
    assert rendered[-1] == [2, 11, 8]
    rows[0]["title"] = "Aardvark"
    subject.catalog_sort.value = "Title"
    BookLedgerApp._catalog_sort_changed(subject)
    assert rendered[-1] == [11, 2, 8]
    assert filter_calls == [
        ("query", "Available", "Science", "Good", "Shelf A"),
        ("query", "Available", "Science", "Good", "Shelf A"),
        ("query", "Available", "Science", "Good", "Shelf A"),
        ("query", "Available", "Science", "Good", "Shelf A"),
    ]


def test_catalog_sort_preferences_survive_navigation():
    seen = []
    subject = SimpleNamespace(
        current_page="Catalog",
        _catalog_sort_value="Copy ID",
        _catalog_sort_descending=True,
        page_title=SimpleNamespace(configure=lambda **_options: None),
        workspace=object(),
        _update_active_navigation=lambda: None,
        _clear_workspace=lambda: None,
        _build_settings=lambda: None,
        _build_catalog_page=lambda inventory=False: seen.append(
            (inventory, subject._catalog_sort_value, subject._catalog_sort_descending)
        ),
    )

    BookLedgerApp.show_page(subject, "Settings")
    BookLedgerApp.show_page(subject, "Catalog")

    assert seen == [(False, "Copy ID", True)]


def test_mobile_indicator_maps_pairing_and_authenticated_connection_states():
    class Label:
        def configure(self, **options):
            self.options = options

    class Variable:
        def set(self, value):
            self.value = value

    subject = SimpleNamespace(
        mobile_connection_status_label=Label(), mobile_connection_status_var=Variable(),
        mobile_connection_service=SimpleNamespace(status="ready", paired=False, connected=False),
        _incoming_reception_active=False,
        logged=[],
        _log_event=lambda event: subject.logged.append(event),
    )
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.mobile_connection_status_var.value.endswith("Not Paired")

    subject.mobile_connection_service.paired = True
    subject.mobile_connection_service.status = "paired"
    subject.mobile_connection_service.connected = False
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.mobile_connection_status_var.value.endswith("Paired - Not Connected")

    subject.mobile_connection_service.connected = True
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.mobile_connection_status_var.value.endswith("Paired - Connected")

    subject._incoming_reception_active = True
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.mobile_connection_status_var.value.endswith("Receiving")

    subject._incoming_reception_active = False
    subject.mobile_connection_service.status = "error"
    subject.mobile_connection_service.connected = False
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.mobile_connection_status_var.value.endswith("Paired - Not Connected")
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.logged == ["mobile_service_failed"]
    subject.mobile_connection_service.status = "ready"
    BookLedgerApp._update_mobile_connection_indicator(subject)
    subject.mobile_connection_service.status = "error"
    BookLedgerApp._update_mobile_connection_indicator(subject)
    assert subject.logged == ["mobile_service_failed", "mobile_service_failed"]


def test_mobile_indicator_server_callback_only_signals_main_thread_poll():
    pending = threading.Event()
    subject = SimpleNamespace(
        _mobile_indicator_refresh_pending=pending,
        after=lambda *_args: (_ for _ in ()).throw(AssertionError("Tk must not be called from the service thread")),
    )

    BookLedgerApp._queue_mobile_indicator(subject)

    assert pending.is_set()


def test_explicit_copy_id_does_not_read_tree_selection(monkeypatch):
    class StaleTree:
        def selection(self):
            raise AssertionError("explicit Copy ID must not consult old Treeview selection")

    selected = []
    row = {"copy_id": 17, "title": "Selected Copy"}
    subject = SimpleNamespace(
        tree=StaleTree(),
        status_var=SimpleNamespace(set=lambda _message: None),
        catalog=SimpleNamespace(get_copy=lambda copy_id: row if copy_id == 17 else None),
        photos=object(),
        _after_save=lambda _message: None,
    )
    monkeypatch.setattr(app_module, "BookForm", lambda *args, **kwargs: selected.append(kwargs["existing"]))

    BookLedgerApp.open_selected_edit(subject, 17)

    assert selected == [row]


def test_inventory_right_click_targets_clicked_copy_and_selects_it():
    tree = FakeTree(clicked="42", selected=("17",))
    opened = []
    subject = SimpleNamespace(
        tree=tree,
        current_page="Inventory",
        show_copy_context_menu=lambda copy_id, x, y: opened.append((copy_id, x, y)),
    )
    event = SimpleNamespace(widget=tree, y=55, x_root=300, y_root=400)
    assert BookLedgerApp._on_inventory_right_click(subject, event) == "break"
    assert tree.selection() == ("42",)
    assert tree.focused == "42"
    assert opened == [(42, 300, 400)]


def test_context_menu_has_approved_options_order_and_disabled_current_status(monkeypatch):
    captured = {}

    class FakeMenu:
        def __init__(self, *_args, **_kwargs):
            self.entries = []
            captured["menu"] = self
            captured["colors"] = _kwargs

        def add_command(self, **kwargs):
            self.entries.append(kwargs)

        def tk_popup(self, x, y):
            self.position = (x, y)

        def grab_release(self):
            pass

    monkeypatch.setattr(app_module.tk, "Menu", FakeMenu)
    row = {"copy_id": 42, "copy_code": "BL-000042", "title": "A Book", "status": "Listed"}
    subject = SimpleNamespace(
        _surface="#213142", _foreground="#edf3fa", _muted="#bfd0df",
        catalog=SimpleNamespace(get_copy=lambda copy_id: row if copy_id == 42 else None),
        status_var=SimpleNamespace(set=lambda _text: None),
        open_copy_details=lambda copy_id: captured.setdefault("view", copy_id),
        open_selected_edit=lambda copy_id: captured.setdefault("edit", copy_id),
        _create_poster=lambda copy_id: captured.setdefault("poster", copy_id),
        _change_copy_status=lambda copy_id, status: None,
        _confirm_delete_not_implemented=lambda copy_id: None,
    )
    BookLedgerApp.show_copy_context_menu(subject, 42, 10, 20)
    menu = captured["menu"]
    assert captured["colors"] == dict(tearoff=0, background="#213142", foreground="#edf3fa",
                                      activebackground="#087F7B", activeforeground="white",
                                      disabledforeground="#8394a6")
    assert [entry["label"] for entry in menu.entries] == [
        "View Details", "Create Poster", "Mark as Available", "Mark as Listed (Current)",
        "Mark as Not for Sale", "Mark as Sold", "Edit Book", "Delete Book",
    ]
    assert menu.entries[3]["state"] == "disabled"
    menu.entries[0]["command"]()
    menu.entries[1]["command"]()
    menu.entries[6]["command"]()
    assert captured["view"] == 42
    assert captured["poster"] == 42
    assert captured["edit"] == 42


def test_inventory_context_menu_is_not_invoked_on_other_pages():
    tree = FakeTree(clicked="42")
    opened = []
    subject = SimpleNamespace(tree=tree, current_page="Dashboard", show_copy_context_menu=opened.append)
    assert BookLedgerApp._on_inventory_right_click(subject, SimpleNamespace(widget=tree, y=55)) == "break"
    assert opened == []


def test_sold_last_sort_preserves_the_requested_order_inside_each_group():
    rows = [
        {"copy_id": 1, "status": "Sold", "price": 5},
        {"copy_id": 2, "status": "Available", "price": 8},
        {"copy_id": 3, "status": "Listed", "price": 2},
        {"copy_id": 4, "status": "Sold", "price": 1},
    ]
    sorted_rows = BookLedgerApp._sold_last_sort(rows, lambda row: row["price"])
    assert [row["copy_id"] for row in sorted_rows] == [3, 2, 4, 1]


def test_sold_thumbnail_gets_gray_overlay_only_when_sold():
    cover = Image.new("RGB", (2, 2), "#ff0000")
    assert BookLedgerApp._sold_thumbnail(cover, "Available") is cover
    sold = BookLedgerApp._sold_thumbnail(cover, "Sold")
    assert sold.getpixel((0, 0)) != cover.getpixel((0, 0))
    assert sold.getpixel((0, 0))[0] < 255 and sold.getpixel((0, 0))[1] > 0


def test_catalog_thumbnail_indicator_follows_physical_copy_status():
    assert BookLedgerApp._catalog_thumbnail_indicator("Available") is None
    assert BookLedgerApp._catalog_thumbnail_indicator("Listed") is None
    assert BookLedgerApp._catalog_thumbnail_indicator("Not for Sale") == "lock"
    assert BookLedgerApp._catalog_thumbnail_indicator("Sold") == "sold"


def test_thumbnail_cache_reuses_pixels_and_tracks_visual_inputs(tmp_path):
    subject = SimpleNamespace(_load_catalog_thumbnail=BookLedgerApp._load_catalog_thumbnail)
    path = tmp_path / "cover.png"
    Image.new("RGB", (20, 30), "red").save(path)
    def thumbnail(status="Available", size=(16, 24)):
        return BookLedgerApp._cached_catalog_thumbnail(subject, path, status, size)

    original = thumbnail()
    assert thumbnail("Listed") is thumbnail("Not for Sale") is original
    assert thumbnail("Sold").getpixel((0, 0)) != original.getpixel((0, 0))
    assert thumbnail("Available", (32, 48)).size == (32, 48)
    Image.new("RGB", (32, 48), "blue").save(path)
    replacement = thumbnail()
    assert replacement.getpixel((0, 0)) == (0, 0, 255)
    assert len(subject._catalog_thumbnail_cache) == 1
    path.unlink()
    with pytest.raises(OSError):
        thumbnail()
    assert not subject._catalog_thumbnail_cache
    Image.new("RGB", (22, 33), "green").save(path)
    assert thumbnail().getpixel((0, 0)) == (0, 128, 0)
    for width in range(1, 70):
        thumbnail(size=(width, width * 2))
    assert len(subject._catalog_thumbnail_cache) == 64
    assert all(key[2] != (16, 24) or key[3] for key in subject._catalog_thumbnail_cache)


def _catalog_test_view(root, parent, tmp_path):
    root.theme_style = ttk.Style(root)
    BookLedgerApp._configure_style(root)
    root.paths = SimpleNamespace(data=tmp_path)
    root.open_copy_details = lambda *_args: None
    root.show_copy_context_menu = lambda *_args: None
    for name in ("_build_copy_cards", "_ensure_catalog_fonts", "_measure_catalog_card_height",
                 "_catalog_photo_path", "_catalog_thumbnail_key", "_catalog_cached_pixels",
                 "_remember_catalog_thumbnail", "_rebind_catalog_card"):
        setattr(root, name, getattr(BookLedgerApp, name).__get__(root))
    for name in ("_catalog_dimensions", "_catalog_thumbnail_indicator", "_catalog_two_line_height",
                 "_catalog_text_block", "_fix_catalog_card_geometry", "_physical_copy_label",
                 "_load_catalog_thumbnail", "_add_not_for_sale_lock"):
        setattr(root, name, getattr(BookLedgerApp, name))
    BookLedgerApp._build_catalog_grid(root, parent)
    return root._catalog_view


def _settle_catalog(root, view):
    deadline = time.monotonic() + 5
    while True:
        root.update()
        root.update_idletasks()
        if view.visible_ready():
            break
        assert time.monotonic() < deadline, "Visible Catalog did not settle"
        time.sleep(.005)


def _viewport_row(copy_id, **overrides):
    row = dict(copy_id=copy_id, copy_code=f"BL-{copy_id:06d}", copy_number=1,
                display_copy_number=1, display_copy_count=1, title=f"Book {copy_id}",
                subtitle=None, author="A. Writer", genre="Fiction", photo_path="missing.jpg",
                status="Available", display_price_minor=100)
    row.update(overrides)
    return row


def test_catalog_grid_reflows_fixed_width_cards_when_width_changes():
    for width, columns in ((403, 1), (404, 2), (605, 2), (606, 3), (807, 3),
                           (808, 4), (1009, 4), (1010, 5), (340, 1)):
        assert CatalogViewport.column_count(width, 190, 12) == columns


@pytest.mark.parametrize("window_cap", [None, (1008, 700)], ids=["native-limits", "small-desktop"])
def test_catalog_grid_renders_fixed_width_cards_left_aligned_at_responsive_sizes(resize_window, window_cap, tmp_path):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk widget geometry tests require a display: {exc}")
    try:
        if window_cap:
            root.maxsize(*(min(cap, limit) for cap, limit in zip(window_cap, root.maxsize())))
        resize_window(root, 1000, 650, "+0+0")
        shell = ttk.Frame(root)
        shell.pack(fill="both", expand=True)
        sidebar = ttk.Frame(shell, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        container = ttk.Frame(shell, padding=(22, 18))
        container.pack(side="left", fill="both", expand=True)
        view = _catalog_test_view(root, container, tmp_path)
        canvas = view.canvas
        assert canvas.cget("background") == root._page_bg
        view.set_rows([_viewport_row(i) for i in range(1, 5)])
        _settle_catalog(root, view)
        for width, height in ((1000, 650), (740, 520), (620, 520), (1280, 800)):
            actual_width, _ = resize_window(root, width, height, "+0+0")
            canvas.yview_moveto(0)
            _settle_catalog(root, view)
            cell_width = CATALOG_CARD_WIDTH + app_module.CATALOG_CARD_GAP
            expected_viewport = actual_width - 210 - 44 - view.scrollbar.winfo_width()
            assert sidebar.winfo_width() == 210
            assert view.scrollbar.winfo_ismapped()
            assert canvas.winfo_width() == expected_viewport
            expected_columns = max(1, expected_viewport // cell_width)
            assert view.columns == expected_columns
            for copy_id, card in view.cards.items():
                line, column = divmod(copy_id - 1, expected_columns)
                assert canvas.coords(card.item) == [
                    column * cell_width + app_module.CATALOG_CARD_GAP // 2,
                    line * (view.card_height + app_module.CATALOG_CARD_GAP) + app_module.CATALOG_CARD_GAP // 2,
                ]
                assert card.widget.winfo_width() == CATALOG_CARD_WIDTH
                assert card.widget.winfo_x() + card.widget.winfo_width() <= expected_viewport
    finally:
        root.destroy()


def test_catalog_cards_keep_equal_text_and_overall_heights_for_long_values(resize_window):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk catalog-card geometry test requires Tcl/Tk: {exc}")
    try:
        # Two portrait cards fit side by side within the hosted client limit.
        root.maxsize(1008, 681)
        resize_window(root, 1008, 681, "+0+0")
        title_font = tkfont.Font(root=root, family="Segoe UI", size=11, weight="bold")
        author_font = tkfont.Font(root=root, family="Segoe UI", size=9)
        parent = ttk.Frame(root)
        parent.pack()
        title_height = BookLedgerApp._catalog_two_line_height(
            parent, title_font, 162
        )
        author_height = BookLedgerApp._catalog_two_line_height(
            parent, author_font, 162
        )

        def make_card(title, author):
            card = ttk.Frame(parent, padding=12, style="Card.TFrame")
            art = tk.Frame(card, width=166, height=249)
            art.pack(pady=(0, 6))
            art.pack_propagate(False)
            title_label = BookLedgerApp._catalog_text_block(
                card,
                truncate_to_two_lines(title, 162, title_font.measure),
                title_font,
                162,
                title_height,
            )
            author_label = BookLedgerApp._catalog_text_block(
                card,
                truncate_to_two_lines(author, 162, author_font.measure),
                author_font,
                162,
                author_height,
                pady=(0, 4),
            )
            card.pack(side="left", padx=app_module.CATALOG_CARD_GAP // 2)
            BookLedgerApp._fix_catalog_card_geometry(card)
            return card, title_label, author_label

        short = make_card("Short title", "Short author")
        long = make_card(
            "Title descenders gypqj " * 10,
            "Author descenders gypqj " * 10,
        )
        root.update_idletasks()

        assert "…" in long[1].cget("text")
        assert "…" in long[2].cget("text")
        assert short[0].winfo_y() == long[0].winfo_y()
        assert short[0].winfo_x() + short[0].winfo_width() <= long[0].winfo_x()
        assert short[0].winfo_height() == long[0].winfo_height()
        for left, right in zip(short[1:], long[1:]):
            assert left.master.winfo_height() == right.master.winfo_height()
        assert short[1].master.winfo_reqheight() == long[1].master.winfo_reqheight()
        assert short[2].master.winfo_reqheight() == long[2].master.winfo_reqheight()
        for label in (*short[1:], *long[1:]):
            assert label.master.winfo_reqheight() >= label.winfo_reqheight()
            assert label.master.winfo_height() >= label.winfo_reqheight()
        assert short[0].cget("height") == long[0].cget("height")
    finally:
        root.destroy()


@pytest.mark.parametrize("dpi", [96, 144])
def test_catalog_card_shows_identity_hierarchy_and_no_price(dpi, tmp_path, resize_window):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk catalog-card rendering requires a display: {exc}")
    original_scaling = root.tk.call("tk", "scaling")
    try:
        root.tk.call("tk", "scaling", dpi / 72)
        width_available, _ = resize_window(root, 1008, 681, "+0+0")
        parent = ttk.Frame(root)
        parent.pack(fill="both", expand=True)
        view = _catalog_test_view(root, parent, tmp_path)
        subject = root
        style = root.theme_style
        Image.new("RGB", (400, 600), "blue").save(tmp_path / "portrait.png")
        row = {
            "copy_id": 7,
            "copy_code": "BL-000007",
            "display_copy_number": 1,
            "display_copy_count": 3,
            "title": "The Brothers Karamazov",
            "subtitle": None,
            "author": "Fyodor Dostoevsky",
            "genre": "Literary Fiction",
            "photo_path": "missing.jpg",
            "status": "Available",
            "display_price_minor": 123456,
        }
        long_row = {
            **row,
            "copy_id": 8,
            "copy_code": "BL-000008",
            "photo_path": "portrait.png",
            "display_copy_number": 2,
            "title": "An exceptionally long title for a representative physical book record " * 2,
            "author": "A very long author name containing several contributors and editors " * 2,
            "genre": "Custom Genre With A Long Descriptive Name For This Book",
        }
        view.set_rows([row, long_row])
        _settle_catalog(root, view)

        card = view.cards[7].widget
        texts = []
        widgets = []

        def collect(widget):
            widgets.append(widget)
            if "text" in widget.keys() and widget.cget("text"):
                texts.append(widget.cget("text"))
            for child in widget.winfo_children():
                collect(child)

        collect(card)
        assert texts[-2] == "BL-000007"
        assert card.cget("style") == "CatalogCard.TFrame"
        assert style.lookup("Card.TLabel", "background") == subject._surface
        assert subject._catalog_title_font.cget("size") == 11
        assert subject._catalog_title_font.cget("weight") == "bold"
        assert subject._catalog_author_font.cget("size") == 9
        assert subject._catalog_genre_font.cget("size") == 8
        for detail in card.winfo_children()[-1].winfo_children():
            assert detail.cget("style") == "CopyDetail.TLabel"
            assert tkfont.Font(root=root, font=style.lookup(detail.cget("style"), "font")).cget("size") == 8
        assert "Photo Unavailable" in texts
        art = card.winfo_children()[0]
        assert art.cget("background") == subject._preview
        width, _, preview = BookLedgerApp._catalog_dimensions(root.winfo_fpixels("1i"))
        assert (card.winfo_width(), art.winfo_width(), art.winfo_height()) == (width, *preview)
        assert art.winfo_x() * 2 + art.winfo_width() == card.winfo_width()
        portrait = view.cards[8].photo_label
        assert (portrait.winfo_x(), portrait.winfo_y()) == (0, 0)
        assert (portrait.winfo_width(), portrait.winfo_height()) == preview
        assert portrait._cover is not None
        assert any("The Brothers Karamazov" in " ".join(text.split()) for text in texts)
        assert any("Fyodor Dostoevsky" in " ".join(text.split()) for text in texts)
        assert any("Literary Fiction" in text for text in texts)
        assert texts[-1] == "Copy 1 of 3"
        assert not any("1234.56" in text or "Price" in text for text in texts)
        genre_label = next(widget for widget in widgets if isinstance(widget, tk.Label) and "Literary Fiction" in widget.cget("text"))
        assert genre_label.cget("image")
        assert genre_label.winfo_width() < card.winfo_width() * 0.75
        assert genre_label.cget("background") != style.lookup("TFrame", "background")
        assert card.winfo_width() == width
        assert {item.winfo_width() for item in (entry.widget for entry in view.cards.values())} == {width}
        assert len({item.winfo_height() for item in (entry.widget for entry in view.cards.values())}) == 1
        long_card = view.cards[8].widget
        assert long_card.winfo_y() == card.winfo_y()
        title_area, author_area = long_card.winfo_children()[1:3]
        for area in (title_area, author_area):
            (label,) = area.winfo_children()
            assert "\n" in label.cget("text") and label.cget("text").endswith("…")
            assert area.winfo_height() >= label.winfo_reqheight()
            assert label.winfo_height() >= label.winfo_reqheight()
        long_labels = [widget.cget("text") for widget in long_card.winfo_children() if isinstance(widget, tk.Label)]
        assert any("Custom Genre" in label for label in long_labels)
        for item in (entry.widget for entry in view.cards.values()):
            for child in item.winfo_children():
                assert child.winfo_x() + child.winfo_width() <= item.winfo_width()
                assert child.winfo_y() + child.winfo_height() <= item.winfo_height()
        opened = []
        subject.show_copy_context_menu = lambda copy_id, *_: opened.append(copy_id)
        for item in (entry.widget for entry in view.cards.values()):
            item.winfo_children()[0].winfo_children()[0].event_generate("<Button-3>")
        assert opened == [7, 8]
        image = portrait._cover
        view.set_rows([long_row, row])
        _settle_catalog(root, view)
        assert view.cards[8].widget is long_card and view.cards[7].widget is card
        assert view.cards[8].photo_label._cover is image
        assert view._visible_ids == [8, 7]
        for copy_id in view._visible_ids:
            view.cards[copy_id].photo_label.event_generate("<Button-3>")
        assert opened == [7, 8, 8, 7]
        view.set_rows([{**long_row, "status": "Sold"}, row])
        _settle_catalog(root, view)
        assert view.cards[8].widget._copy_id == 8
        assert "SOLD" in [
            child.cget("text")
            for child in view.cards[8].widget.winfo_children()[0].winfo_children()
        ]
        Image.new("RGB", (400, 600), "green").save(tmp_path / "retry.png")
        retry_row = {**long_row, "photo_path": "retry.png"}

        def fail_decode(*_args):
            raise OSError("Temporary file access failure")

        subject._load_catalog_thumbnail = fail_decode
        view.set_rows([retry_row])
        _settle_catalog(root, view)
        assert view.cards[8].photo_label.cget("text") == "Photo Unavailable"
        subject._load_catalog_thumbnail = BookLedgerApp._load_catalog_thumbnail
        view.set_rows([retry_row])
        _settle_catalog(root, view)
        assert view.cards[8].photo_label._cover is not None
    finally:
        root.tk.call("tk", "scaling", original_scaling)
        root.destroy()


def test_catalog_viewport_bounds_widgets_and_targets_exact_copy_after_jumps(tmp_path, resize_window):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk Catalog viewport requires a display: {exc}")
    try:
        resize_window(root, 1008, 681, "+0+0")
        parent = ttk.Frame(root)
        parent.pack(fill="both", expand=True)
        view = _catalog_test_view(root, parent, tmp_path)
        rows = [_viewport_row(i) for i in range(1, 801)]
        view.set_rows(rows)
        _settle_catalog(root, view)
        assert view._visible_ids[0] == 1
        assert len(view.cards) < 40
        first = view.cards[1].widget
        view.canvas.yview_moveto(1)
        _settle_catalog(root, view)
        assert view._visible_ids[-1] == 800
        assert len(view.cards) < 40
        assert not first.winfo_exists() or first._copy_id != 1
        opened = []
        root.show_copy_context_menu = lambda copy_id, *_args: opened.append(copy_id)
        view.cards[800].photo_label.event_generate("<Button-3>")
        assert opened == [800]
        view.set_rows(list(reversed(rows)))
        _settle_catalog(root, view)
        assert view._visible_ids[-1] == 1
        view.set_rows([])
        _settle_catalog(root, view)
        assert view.cards == {}
        assert view.canvas.yview() == (0.0, 1.0)
        view.set_rows(rows[:5])
        _settle_catalog(root, view)
        assert set(view.cards) == set(range(1, 6))
        parent.destroy()
        root.update()
        assert view._closed and not view.cards and not view._jobs
    finally:
        root.destroy()


def test_catalog_decode_stays_off_tk_thread_and_closes_during_work(tmp_path, resize_window):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk Catalog viewport requires a display: {exc}")
    started, release = threading.Event(), threading.Event()
    try:
        resize_window(root, 1008, 681, "+0+0")
        parent = ttk.Frame(root)
        parent.pack(fill="both", expand=True)
        view = _catalog_test_view(root, parent, tmp_path)
        Image.new("RGB", (40, 60), "red").save(tmp_path / "cover.png")

        def decode(*_args):
            assert threading.current_thread() is not threading.main_thread()
            started.set()
            assert release.wait(5)
            return Image.new("RGB", (166, 249), "red")

        root._load_catalog_thumbnail = decode
        view.set_rows([_viewport_row(i, photo_path="cover.png") for i in range(1, 101)])
        root.update()
        assert started.wait(1)
        assert not view.visible_ready()
        assert len(view._jobs) <= view.WORKERS
        view.canvas.yview_moveto(1)
        root.update()
        assert view._visible_ids[-1] == 100
        parent.destroy()
        root.update()
        assert view._closed and not view._jobs
    finally:
        release.set()
        root.destroy()


def test_dashboard_metrics_actions_and_recent_gallery(resize_window, tmp_path):
    class DashboardWindow(BookLedgerApp):
        def __init__(self):
            app_module._WindowBase.__init__(self, themename="flatly", hdpi=False)

    previous = tk._default_root
    try:
        root = DashboardWindow()
    except tk.TclError as exc:
        if tk._default_root is not previous and isinstance(tk._default_root, DashboardWindow):
            tk._default_root.destroy()
        pytest.skip(f"Tk dashboard requires a display: {exc}")
    original_scaling = root.tk.call("tk", "scaling")
    try:
        root.tk.call("tk", "scaling", 4 / 3)
        resize_window(root, 1008, 681, "+0+0")
        root.theme_style = root.style
        root.workspace = ttk.Frame(root)
        # Exercise a wide virtual workspace even on the constrained runner.
        root.workspace.place(x=0, y=0, width=1060, height=550)
        root._mousewheel_router = app_module.MouseWheelRouter(root)
        root._catalog_action_buttons = []
        root._incoming_reception_active = False
        root.paths = SimpleNamespace(data=tmp_path)
        counts = {"Total copies": 15, "Distinct Titles": 9, "Available": 6,
                  "Listed": 4, "Not for Sale": 3, "Sold": 2}
        rows = [dict(copy_id=i, copy_code=f"BL-{i:06d}", display_copy_number=i,
                     display_copy_count=9, status="Available", title="Same book", author="A. Writer",
                     photo_path="missing.png", genre="Fiction", display_price_minor=56789)
                for i in range(9, 4, -1)]
        root.catalog = SimpleNamespace(counts=lambda: counts, dashboard_additions=lambda: (rows, 1, 3, 4, 12))
        clicked = []
        root.open_add_form = lambda: clicked.append("add")
        root.show_page = clicked.append
        root._open_poster_folder = lambda: clicked.append("folder")
        root.create_backup = lambda: clicked.append("backup")
        root.open_copy_details = clicked.append

        for theme in ("clam", "flatly", "bootstrap-light", "bootstrap-dark"):
            root._clear_workspace()
            app_module.apply_theme_to_style(root.theme_style, theme)
            root._configure_style()
            root._build_dashboard()
            root.update()
            canvas, scrollbar = root.workspace.winfo_children()
            (body,) = canvas.winfo_children()
            cards, actions, recent, summary = body.winfo_children()
            assert cards.grid_size() == (6, 1)
            for group in (cards, summary.winfo_children()[1]):
                assert all(card.winfo_children()[0].cget("style") == "Counter.TLabel"
                           for card in group.winfo_children())
            metrics = [tuple(label.cget("text") for label in card.winfo_children())
                       for card in cards.winfo_children()]
            assert metrics == [(name.title() if name == "Total copies" else name, str(value))
                               for name, value in counts.items()]
            buttons = actions.winfo_children()[1].winfo_children()
            assert len(buttons) == 4
            assert buttons[0] in root._catalog_action_buttons
            clicked.clear()
            for button in buttons:
                button.invoke()
            assert clicked == ["add", "Catalog", "folder", "backup"]
            gallery = recent.winfo_children()[1]
            assert gallery.grid_size() == (5, 1)
            additions = summary.winfo_children()[1]
            assert additions.grid_size() == (4, 1)
            assert [tuple(w.cget("text") for w in card.winfo_children()) for card in additions.winfo_children()] == [
                ("Added today", "1"), ("Added this week", "3"), ("Added this month", "4"), ("Added this year", "12")]
            for row, card in zip(rows, gallery.winfo_children(), strict=True):
                footer = card.winfo_children()[-1]
                assert [w.cget("text") for w in footer.winfo_children()] == [
                    row["copy_code"], f"Copy {row['copy_id']} of 9"]
                assert card.winfo_children()[0].winfo_children()[0].cget("text") == "Photo Unavailable"
            def visible_text(widget):
                if "text" in widget.keys():
                    yield str(widget.cget("text"))
                for child in widget.winfo_children():
                    yield from visible_text(child)

            assert not any("567.89" in text or "Price" in text for text in visible_text(gallery))
            target = gallery.winfo_children()[1].winfo_children()[0]
            for _ in range(2):
                target.event_generate("<ButtonPress-1>", x=10, y=10)
                target.event_generate("<ButtonRelease-1>", x=10, y=10)
            assert clicked[-1] == 8
            root.workspace.place_configure(width=710)
            root.update()
            assert cards.grid_size() == (3, 2)
            assert gallery.grid_size() == (3, 2)
            assert additions.grid_size() == (2, 2)
            for group in (cards.winfo_children(), buttons, gallery.winfo_children(), additions.winfo_children()):
                widths = [w.winfo_width() for w in group]
                assert max(widths) - min(widths) <= 1
                assert all(w.winfo_x() + w.winfo_width() <= w.master.winfo_width() for w in group)
                assert all(w.winfo_width() >= w.winfo_reqwidth() for w in group)
            assert scrollbar.winfo_ismapped() and canvas.yview()[1] < 1
            canvas.yview_moveto(1)
            root.update()
            assert canvas.yview()[1] == 1
            assert summary.winfo_rooty() + summary.winfo_height() <= canvas.winfo_rooty() + canvas.winfo_height()
            root.workspace.place_configure(width=1060)
            root.update()
            assert cards.grid_size() == (6, 1)

        # Follow the same refresh path as saving or trashing a physical copy.
        rows.clear()
        root.current_page = "Dashboard"
        root.status_var = tk.StringVar(root)
        root.page_title = ttk.Label(root)
        root.nav_buttons = {}
        root.show_page = BookLedgerApp.show_page.__get__(root)
        root._after_save("Book removed.")
        root.update()
        body = root.workspace.winfo_children()[0].winfo_children()[0]
        gallery = body.winfo_children()[2].winfo_children()[1]
        assert gallery.winfo_children()[0].cget("text") == "Add a book to see it here."
    finally:
        root.tk.call("tk", "scaling", original_scaling)
        root.destroy()


def test_rounded_intake_and_library_controls_reuse_native_elements(resize_window):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk intake geometry requires a display: {exc}")
    try:
        resize_window(root, 960, 700, "+0+0")
        style = root.theme_style = ttk.Style(root)
        ttk.Style.theme_use(style, "clam")
        BookLedgerApp._configure_style(root)
        tiles = dict(style._library_tiles)
        BookLedgerApp._configure_style(root)
        assert style._library_tiles == tiles
        assert not style.layout("TButton")[0][0].startswith("BookLedger.")
        assert not style.layout("TCombobox")[0][0].startswith("BookLedger.")
        for name in ("Library.TButton", "LibraryPrimary.TButton", "Filter.Library.TButton",
                     "Intake.LibraryPrimary.TButton", "Library.TCombobox"):
            assert style.layout(name)[0][0].startswith("BookLedger.")
            assert style.lookup(name, "bordercolor", ("focus",)) != style.lookup(name, "bordercolor")
        root.workspace = ttk.Frame(root, style="Workspace.TFrame")
        root.workspace.pack(fill="both", expand=True)
        calls = []
        root.open_add_form = lambda: calls.append("intake")
        root._incoming_reception_active = False
        root._catalog_action_buttons = []
        root._catalog_action_button = lambda *args, **kw: BookLedgerApp._catalog_action_button(root, *args, **kw)
        BookLedgerApp._build_acquisitions(root)
        root.update_idletasks()
        canvas = next(w for w in root.workspace.winfo_children() if isinstance(w, tk.Canvas))
        intake, rules, mobile = canvas.winfo_children()[0].winfo_children()
        assert mobile.winfo_children()[0].cget("text") == "Add Books Using Mobile App"
        assert intake.cget("style") == rules.cget("style") == "LibraryPanel.TFrame"
        (button,) = root._catalog_action_buttons
        assert isinstance(button, ttk.Button)
        assert button.cget("style") == "Intake.LibraryPrimary.TButton"
        assert button.cget("takefocus") != "0"
        for state in ("active", "pressed", "focus", "disabled"):
            button.state([state])
            root.update_idletasks()
            assert button.instate([state])
            if state == "disabled":
                button.invoke()
                assert calls == []
            button.state(["!" + state])
        button.invoke()
        assert calls == ["intake"]
    finally:
        root.destroy()


def _resize_inventory(root, resize_window, mapped_limit):
    if mapped_limit:
        # The hosted client limit only becomes known when the root is mapped.
        def limit_client(event):
            if event.widget is root:
                root.maxsize(1008, 681)

        root.bind("<Map>", limit_client, add="+")
    actual = resize_window(root, 960, 700, "+0+0")
    if mapped_limit:
        assert actual == (960, 681)
    elif root.maxsize()[0] >= 960 and root.maxsize()[1] >= 700:
        assert actual == (960, 700)


@pytest.mark.parametrize("mapped_limit", [False, True], ids=["native-limits", "mapped-limit"])
def test_inventory_tree_keeps_all_columns_and_horizontal_scrollbar_reachable(resize_window, mapped_limit):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk inventory geometry requires a display: {exc}")
    try:
        _resize_inventory(root, resize_window, mapped_limit)
        parent = ttk.Frame(root, padding=12)
        parent.pack(fill="both", expand=True)
        subject = SimpleNamespace(current_page="Inventory")
        BookLedgerApp._make_tree(
            subject,
            parent,
            columns=("code", "copy_number", "title", "author", "genre", "format", "condition", "location", "price", "status"),
            headings=("Copy ID", "Copy #", "Title", "Author", "Genre", "Format", "Condition", "Location", "Price (PHP)", "Status"),
        )
        root.update_idletasks()

        assert subject.tree["columns"] == ("code", "copy_number", "title", "author", "genre", "format", "condition", "location", "price", "status")
        assert subject.tree.cget("style") == "Inventory.Treeview"
        assert subject.tree.heading("code")["text"] == "Copy ID"
        assert subject.tree.heading("price")["text"] == "Price (PHP)"
        assert subject.tree_container.winfo_width() <= parent.winfo_width()
        assert subject.tree.winfo_ismapped()
        horizontal = subject.tree_container.grid_slaves(row=1, column=0)[0]
        assert isinstance(horizontal, ttk.Scrollbar)
        assert str(horizontal.cget("orient")) == "horizontal"
        assert horizontal.winfo_ismapped()
        assert horizontal.winfo_y() + horizontal.winfo_height() <= subject.tree_container.winfo_height()
        subject.tree.xview_moveto(1.0)
        root.update_idletasks()
        assert horizontal.get()[1] == 1.0
    finally:
        root.destroy()


@pytest.mark.parametrize("mapped_limit", [False, True], ids=["native-limits", "mapped-limit"])
def test_inventory_filter_toolbar_stays_inside_a_small_supported_workspace(resize_window, mapped_limit):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk inventory toolbar geometry requires a display: {exc}")
    try:
        _resize_inventory(root, resize_window, mapped_limit)
        shell = ttk.Frame(root)
        shell.pack(fill="both", expand=True)
        sidebar = ttk.Frame(shell, width=210)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        workspace = ttk.Frame(shell, padding=(22, 18))
        workspace.pack(side="left", fill="both", expand=True)
        clicked = []
        subject = SimpleNamespace(
            workspace=workspace,
            current_page="Inventory",
            catalog=SimpleNamespace(
                list_locations=lambda: ("Shelf A", "Shelf B"),
                list_genres=lambda: ("Science", "General Knowledge", "Social Science"),
            ),
            theme_style=ttk.Style(root),
            currency="PHP",
            open_add_form=lambda: clicked.append("add"),
            open_selected_edit=lambda: clicked.append("edit"),
            _clear_filters=lambda: clicked.append("clear"),
            _catalog_action_button=lambda parent, **options: ttk.Button(parent, **options),
            _make_tree=lambda parent, **options: BookLedgerApp._make_tree(subject, parent, **options),
            _on_tree_double_click=lambda _event: None,
            _on_inventory_right_click=lambda _event: None,
            _sort_inventory=lambda _column: None,
            _populate_catalog=lambda: clicked.append("filter"),
        )
        BookLedgerApp._configure_style(subject)
        BookLedgerApp._build_catalog_page(subject, inventory=True)
        root.update_idletasks()

        assert sidebar.winfo_width() == 210
        assert workspace.winfo_width() <= root.winfo_width() - sidebar.winfo_width()
        toolbar = next(
            child for child in workspace.winfo_children()
            if isinstance(child, ttk.Frame) and child.cget("style") == "Toolbar.TFrame"
        )
        assert toolbar.winfo_width() <= workspace.winfo_width()
        assert max(
            child.winfo_x() + child.winfo_width() for child in toolbar.winfo_children()
        ) <= toolbar.winfo_width()
        assert subject.tree_container.winfo_width() <= workspace.winfo_width()
        for button in workspace.winfo_children()[0].winfo_children():
            if isinstance(button, ttk.Button):
                button.invoke()
        combo = next(w for w in toolbar.winfo_children() if isinstance(w, ttk.Combobox))
        assert combo.instate(["readonly"])
        combo.current(1)
        combo.event_generate("<<ComboboxSelected>>")
        assert subject.genre_filter.get() == "Science"
        next(w for w in toolbar.winfo_children() if isinstance(w, ttk.Button)).invoke()
        assert clicked == ["filter", "add", "edit", "filter", "clear"]
    finally:
        root.destroy()


@pytest.mark.parametrize(("mode", "extension"), (("RGB", ".jpg"), ("RGBA", ".png")))
def test_catalog_thumbnail_uses_centered_cover_and_preserves_status_output(tmp_path, mode, extension):
    path = tmp_path / f"cover{extension}"
    cover = Image.new(mode, (640, 900), "#49627f")
    draw = ImageDraw.Draw(cover)
    for y in range(0, 900, 12):
        draw.line((0, y, 639, y), fill="#243b68" if y % 24 else "#e28f3a", width=3)
    cover.save(path)

    for status in ("Available", "Sold"):
        with Image.open(path) as source:
            expected = ImageOps.fit(source.convert("RGB"), (166, 249), Image.Resampling.LANCZOS)
            expected = BookLedgerApp._sold_thumbnail(expected, status)

        actual = BookLedgerApp._load_catalog_thumbnail(path, status)

        assert actual.size == expected.size
        assert actual.mode == "RGB"
        assert actual.tobytes() == expected.tobytes()


@pytest.mark.parametrize(("dpi", "width", "preview"), [
    (96, 190, (166, 249)), (120, 238, (208, 312)), (144, 284, (248, 372)), (192, 380, (332, 498)),
])
def test_catalog_dimensions_scale_as_portrait(dpi, width, preview):
    card, gap, size = BookLedgerApp._catalog_dimensions(dpi)
    assert (card, size) == (width, preview)
    assert size[0] * 3 == size[1] * 2
    assert gap % 2 == 0 and card > size[0]


@pytest.mark.parametrize("original", [
    (400, 600), (600, 300), (450, 450), (100, 600), (20, 30), (800, 40),
])
def test_catalog_thumbnail_fills_preview_with_centered_crop_and_keeps_source(tmp_path, original):
    path = tmp_path / "book.png"
    width, height = original
    image = Image.new("RGB", original, "red")
    # Mark the largest centered 2:3 rectangle. An off-center or stretched
    # thumbnail would include red or distort the circle at its center.
    unit = min(width / 2, height / 3)
    cx, cy = width / 2, height / 2
    draw = ImageDraw.Draw(image)
    draw.rectangle((cx - unit, cy - 1.5 * unit, cx + unit, cy + 1.5 * unit), fill="white")
    radius = unit / 2
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill="black")
    image.save(path)
    stored = path.read_bytes()
    result = BookLedgerApp._load_catalog_thumbnail(path, "Available")
    assert result.size == (166, 249)
    for x in (8, 157):
        for y in (8, 240):
            assert min(result.getpixel((x, y))) > 220
    black = result.convert("L").point(lambda value: 255 if value < 128 else 0)
    left, top, right, bottom = black.getbbox()
    # Allow a source pixel of rasterization error for very small originals.
    tolerance = 1 + 83 / unit
    assert abs((right - left) - (bottom - top)) <= tolerance
    assert abs((left + right) / 2 - 83) <= tolerance
    assert abs((top + bottom) / 2 - 124.5) <= tolerance
    assert abs(right - left - 83) <= tolerance
    assert path.read_bytes() == stored


def test_hover_tooltip_is_screen_clamped_and_stays_outside_parent_layout(monkeypatch):
    class Tip:
        def __init__(self, parent):
            self.parent = parent
            self.geometry = None
            self.overrideredirect = False
            self.attributes = {}

        def wm_overrideredirect(self, value):
            self.overrideredirect = value

        def wm_attributes(self, name, value):
            self.attributes[name] = value

        def wm_geometry(self, value):
            self.geometry = value

        def update_idletasks(self):
            pass

        def winfo_reqwidth(self):
            return 300

        def winfo_reqheight(self):
            return 100

        def winfo_screenwidth(self):
            return 1920

        def winfo_screenheight(self):
            return 1080

    class Label:
        def __init__(self, *_args, **_kwargs):
            pass

        def pack(self):
            pass

    tips = []
    monkeypatch.setattr(app_module.tk, "Toplevel", lambda parent: tips.append(Tip(parent)) or tips[-1])
    monkeypatch.setattr(app_module.ttk, "Label", Label)
    parent = object()
    subject = SimpleNamespace(
        _hover_tooltip=None,
        _hide_hover_tooltip=lambda _event=None: None,
        winfo_toplevel=lambda: parent,
    )
    event = SimpleNamespace(x_root=1915, y_root=1075)

    BookLedgerApp._show_hover_tooltip(subject, event, "Full explanation remains available")

    assert subject._hover_tooltip.overrideredirect
    assert subject._hover_tooltip.parent is parent
    assert subject._hover_tooltip.attributes["-topmost"]
    assert subject._hover_tooltip.geometry == "+1603+963"


def test_tooltip_uses_floating_window_without_managing_parent_layout(monkeypatch):
    events = []

    class Tip:
        def __init__(self, parent):
            self.parent = parent

        def wm_overrideredirect(self, _value):
            pass

        def wm_attributes(self, *_args):
            pass

        def wm_geometry(self, _value):
            pass

        def update_idletasks(self):
            pass

        def winfo_reqwidth(self):
            return 100

        def winfo_reqheight(self):
            return 60

        def winfo_screenwidth(self):
            return 1280

        def winfo_screenheight(self):
            return 800

    class Label:
        def __init__(self, parent, **_kwargs):
            events.append(("label-parent", parent))

        def pack(self):
            events.append(("pack-tooltip-label",))

    root = object()
    panel = object()
    monkeypatch.setattr(app_module.tk, "Toplevel", lambda parent: events.append(("toplevel-parent", parent)) or Tip(parent))
    monkeypatch.setattr(app_module.ttk, "Label", Label)
    subject = SimpleNamespace(
        _hover_tooltip=None,
        _hide_hover_tooltip=lambda _event=None: None,
        winfo_toplevel=lambda: root,
    )

    BookLedgerApp._show_hover_tooltip(subject, SimpleNamespace(x_root=100, y_root=100), "Help")

    assert subject._hover_tooltip.parent is root
    assert events == [("toplevel-parent", root), ("label-parent", subject._hover_tooltip), ("pack-tooltip-label",)]
    assert all(panel is not event for event in events)


def test_tooltip_wraps_inside_available_panel_space_to_avoid_adjacent_controls(monkeypatch):
    captured = {}

    class Tip:
        def __init__(self, _parent):
            pass

        def wm_overrideredirect(self, _value):
            pass

        def wm_attributes(self, *_args):
            pass

        def wm_geometry(self, value):
            captured["geometry"] = value

        def update_idletasks(self):
            pass

        def winfo_reqwidth(self):
            return captured["wraplength"] + 16

        def winfo_reqheight(self):
            return 80

        def winfo_screenwidth(self):
            return 1280

        def winfo_screenheight(self):
            return 800

    class Label:
        def __init__(self, _parent, *, wraplength, **_kwargs):
            captured["wraplength"] = wraplength

        def pack(self):
            pass

    panel = SimpleNamespace(winfo_width=lambda: 494, winfo_rootx=lambda: 246)
    widget = SimpleNamespace(_tooltip_bounds=panel)
    monkeypatch.setattr(app_module.tk, "Toplevel", Tip)
    monkeypatch.setattr(app_module.ttk, "Label", Label)
    subject = SimpleNamespace(
        _hover_tooltip=None,
        _hide_hover_tooltip=lambda _event=None: None,
        winfo_toplevel=lambda: object(),
    )

    BookLedgerApp._show_hover_tooltip(subject, SimpleNamespace(x_root=493, y_root=198, widget=widget), "Readable help")

    assert captured["wraplength"] == 215
    assert captured["geometry"] == "+505+210"
    assert int(captured["geometry"].split("+")[1]) + captured["wraplength"] + 16 <= 740


def test_preferences_delete_tooltip_has_no_info_icon_and_preserves_row_geometry():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk UI geometry test requires Tcl/Tk: {exc}")
    root.geometry("1000x700")
    root._hide_hover_tooltip = lambda event=None: BookLedgerApp._hide_hover_tooltip(root, event)
    parent = ttk.Frame(root, padding=12)
    parent.pack(fill="both", expand=True)
    subject = SimpleNamespace(
        _show_hover_tooltip=lambda event, message: BookLedgerApp._show_hover_tooltip(root, event, message),
        _hide_hover_tooltip=lambda event=None: BookLedgerApp._hide_hover_tooltip(root, event),
        _value_drag_motion=lambda event: None,
        _value_drag_start=lambda *args: None,
        _value_drag_end=lambda event=None: None,
        _value_list_editors={},
    )
    try:
        def geometry(widget):
            return (widget.winfo_rootx(), widget.winfo_rooty(), widget.winfo_width(), widget.winfo_height())

        for index, (title, kind) in enumerate((
            ("Genre", "genre"),
            ("Format", "format"),
            ("Location", "location"),
        )):
            BookLedgerApp._build_value_list_editor(
                subject,
                parent,
                title,
                kind,
                lambda: ["Assigned value", "Unassigned value"],
                lambda value: int(value == "Assigned value"),
                lambda value: value,
                lambda old, new: new,
                lambda _value: None,
                row=index,
                column=0,
            )
        root.update()
        for title in ("Genre", "Format", "Location"):
            outer = next(child for child in parent.winfo_children() if child.winfo_children()[0].cget("text") == title)
            panel = outer.winfo_children()[1]
            list_frame = next(child for child in panel.winfo_children() if isinstance(child, ttk.Frame))
            canvas = next(child for child in list_frame.winfo_children() if isinstance(child, tk.Canvas))
            rows = next(child for child in canvas.winfo_children() if isinstance(child, ttk.Frame))
            assigned_row, unassigned_row = rows.winfo_children()
            assigned_buttons = {child.cget("text"): child for child in assigned_row.winfo_children() if isinstance(child, ttk.Button)}
            unassigned_buttons = {child.cget("text"): child for child in unassigned_row.winfo_children() if isinstance(child, ttk.Button)}
            assert not any(
                isinstance(child, ttk.Label) and child.cget("text") == "ⓘ"
                for row in (assigned_row, unassigned_row)
                for child in row.winfo_children()
            ), f"{title} rows should not contain redundant information icons"
            assert str(assigned_buttons["Delete"].cget("state")) == "disabled"
            assert str(unassigned_buttons["Delete"].cget("state")) == "normal"
            for name in ("Rename", "Delete"):
                assert geometry(assigned_buttons[name])[0] == geometry(unassigned_buttons[name])[0]
                assert geometry(assigned_buttons[name])[2:] == geometry(unassigned_buttons[name])[2:]

            buttons = assigned_buttons
            before = {name: geometry(buttons[name]) for name in ("Rename", "Delete")}
            delete_button = buttons["Delete"]
            event = SimpleNamespace(x_root=delete_button.winfo_rootx(), y_root=delete_button.winfo_rooty(), widget=delete_button)
            BookLedgerApp._show_hover_tooltip(root, event, f"{title} assignments remain protected.")
            root.update()
            visible = {name: geometry(buttons[name]) for name in ("Rename", "Delete")}
            assert root._hover_tooltip.winfo_exists()
            assert "assignments remain protected" in root._hover_tooltip.winfo_children()[0].cget("text")
            assert visible == before, f"{title} row moved while its tooltip was visible"

            BookLedgerApp._hide_hover_tooltip(root)
            root.update()
            hidden = {name: geometry(buttons[name]) for name in ("Rename", "Delete")}
            assert hidden == before, f"{title} row moved after its tooltip was dismissed"
    finally:
        root.destroy()


def test_customize_section_uses_two_equal_button_columns_and_full_width_url_entry():
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk UI geometry test requires Tcl/Tk: {exc}")
    root.geometry("1000x700")
    parent = ttk.Frame(root, padding=12)
    parent.pack(fill="both", expand=True)
    catalog = SimpleNamespace()
    for name, values in {
        "list_genres": [], "list_formats": [], "list_locations": [],
    }.items():
        setattr(catalog, name, lambda values=values: values)
    for name in (
        "value_assignment_count", "location_assignment_count",
    ):
        setattr(catalog, name, lambda *_args: 0)
    for name in ("add_genre", "rename_genre", "delete_genre", "add_format", "rename_format", "delete_format", "add_location", "rename_location", "delete_location"):
        setattr(catalog, name, lambda *_args: None)
    subject = SimpleNamespace(
        catalog=catalog,
        config_store=SimpleNamespace(get=lambda *_args: ""),
        _theme_options=app_module.THEME_OPTIONS,
        _available_theme_names=("flatly", "bootstrap-light"),
        _theme_name_by_label=dict(app_module.THEME_OPTIONS),
        _theme_label_by_name={key: label for label, key in app_module.THEME_OPTIONS},
        _active_theme="bootstrap-light",
        _apply_theme_selection=lambda: None,
        _show_hover_tooltip=lambda *_args: None,
        _hide_hover_tooltip=lambda *_args: None,
        _change_shop_logo=lambda: None,
        _clear_shop_logo=lambda: None,
        _save_shop_url=lambda: None,
        _clear_shop_url=lambda: None,
    )
    subject._build_value_list_editor = lambda *args, **kwargs: BookLedgerApp._build_value_list_editor(subject, *args, **kwargs)

    try:
        BookLedgerApp._build_preferences(subject, parent)
        root.update()
        outer = next(child for child in parent.winfo_children() if child.winfo_children()[0].cget("text") == "Customize")
        customize = outer.winfo_children()[1]
        buttons = {child.cget("text"): child for child in customize.winfo_children() if isinstance(child, ttk.Button)}
        radios = [w for w in customize.winfo_children() if isinstance(w, ttk.Frame)]
        assert [w.cget("text") for w in radios[0].winfo_children()] == ["Light", "Dark"]
        assert [w.cget("text") for w in radios[1].winfo_children()] == list(app_module.ACCENTS)
        assert subject.theme_var.get() == "Light"
        assert subject.accent_var.get() == "Teal"
        names = ("Change Logo", "Clear Logo", "Add Logo Link", "Clear Logo Link")
        assert set(names) <= set(buttons)
        assert {buttons[name].cget("width") for name in names} == {16}
        assert len({buttons[name].winfo_height() for name in names}) == 1
        assert buttons["Change Logo"].grid_info()["row"] == buttons["Clear Logo"].grid_info()["row"]
        assert buttons["Add Logo Link"].grid_info()["row"] == buttons["Clear Logo Link"].grid_info()["row"]
        assert buttons["Change Logo"].winfo_rootx() < buttons["Clear Logo"].winfo_rootx()
        assert buttons["Add Logo Link"].winfo_rootx() < buttons["Clear Logo Link"].winfo_rootx()
        url_entry = subject.shop_url_entry
        assert url_entry.grid_info()["row"] == 5
        assert url_entry.grid_info()["columnspan"] == 2
        assert url_entry.winfo_width() > buttons["Change Logo"].winfo_width()
    finally:
        root.destroy()


def test_theme_selection_applies_only_supported_names_and_persists_for_restart(tmp_path, monkeypatch):
    class Value:
        def __init__(self, value):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class ThemeStyle:
        def __init__(self):
            self.current = "flatly"
            self.fail_on = None

        def theme_use(self, name=None):
            if name is None:
                return self.current
            if name not in ("clam", "flatly", "bootstrap-light", "bootstrap-dark"):
                raise tk.TclError(name)
            if name == self.fail_on:
                self.current = name
                raise AttributeError("'NoneType' object has no attribute 'name'")
            self.current = name
            return name

    config_path = tmp_path / "config.json"
    store = AppConfigStore(config_path)
    store.set(("preferences", "shop_url"), "https://shop.example/books")
    style = ThemeStyle()
    native_theme_calls = []

    def native_theme_use(style_obj, name=None):
        if name is None:
            return style_obj.current
        native_theme_calls.append(name)
        if name != "clam":
            raise tk.TclError(name)
        style_obj.current = name
        return name

    monkeypatch.setattr(app_module.ttk.Style, "theme_use", native_theme_use)
    status = Value("")
    theme_options = app_module.THEME_OPTIONS
    subject = SimpleNamespace(
        theme_var=Value("Flatly"),
        theme_style=style,
        _theme_options=theme_options,
        _available_theme_names=tuple(name for _label, name in theme_options),
        _theme_name_by_label={label: name for label, name in theme_options},
        _theme_label_by_name={name: label for label, name in theme_options},
        config_store=store,
        status_var=status,
        _configure_style=lambda: None,
        _log_event=lambda *_args, **_kwargs: None,
    )

    assert store.get(("preferences", "shop_url")) == "https://shop.example/books"

    assert app_module.available_theme_options(
        ("flatly", "bootstrap-light", "bootstrap-dark"), ("clam", "alt")
    ) == theme_options
    assert app_module.available_theme_options(
        ("flatly", "bootstrap-light", "bootstrap-dark"), ("alt",)
    ) == theme_options
    assert dict(theme_options) == {
        "Light": "bootstrap-light",
        "Dark": "bootstrap-dark",
    }

    for label, theme_name in theme_options:
        subject.theme_var.set(label)
        assert BookLedgerApp._apply_theme_selection(subject)
        assert style.theme_use() == theme_name
        reloaded = AppConfigStore(config_path)
        assert reloaded.get(("preferences", "theme")) == theme_name
    assert native_theme_calls == []
    assert app_module.resolve_theme_name(
        subject._available_theme_names,
        reloaded.get(("preferences", "theme")),
        "flatly",
    ) == "bootstrap-dark"

    subject.theme_var.set("unsupported-theme")
    assert not BookLedgerApp._apply_theme_selection(subject)
    assert "supported theme" in status.get()
    assert subject.theme_var.get() == "unsupported-theme"
    assert style.theme_use() == "bootstrap-dark"
    assert reloaded.get(("preferences", "theme")) == "bootstrap-dark"

    subject.theme_var.set("Light")
    assert BookLedgerApp._apply_theme_selection(subject)
    style.fail_on = "bootstrap-dark"
    subject.theme_var.set("Dark")
    assert not BookLedgerApp._apply_theme_selection(subject)
    assert style.theme_use() == "bootstrap-light"
    assert subject.theme_var.get() == "Light"
    assert "Could not apply theme" in status.get()
    assert "NoneType" in status.get()
    assert reloaded.get(("preferences", "theme")) == "bootstrap-light"

    store.set(("preferences", "theme"), "missing-theme")
    assert app_module.resolve_theme_name(subject._available_theme_names, "missing-theme", "bootstrap-light") == "bootstrap-light"
    for legacy in ("clam", "flatly"):
        assert app_module.resolve_theme_name(subject._available_theme_names, legacy, "bootstrap-dark") == "bootstrap-light"
    assert AppConfigStore(config_path).get(("preferences", "theme")) == "missing-theme"


def test_default_theme_prefers_light_and_falls_back_to_available_theme():
    assert app_module.default_theme_name(("bootstrap-dark", "bootstrap-light"), "bootstrap-dark") == "bootstrap-light"
    assert app_module.default_theme_name(("flatly", "bootstrap-dark"), "bootstrap-dark") == "bootstrap-dark"
    assert app_module.default_theme_name(("bootstrap-dark",), "bootstrap-dark") == "bootstrap-dark"
    assert app_module.default_theme_name((), "") == ""


@pytest.mark.parametrize(
    "active_theme, native_theme",
    [("clam", True), ("flatly", False), ("bootstrap-light", False), ("bootstrap-dark", False)],
)
def test_configure_style_uses_the_matching_ttk_configure_call(
    active_theme, native_theme, monkeypatch
):
    calls = []
    maps = []

    class ThemeStyle:
        def theme_use(self):
            return active_theme

        def configure(self, style_name, **options):
            calls.append(("ttkbootstrap", style_name, options))

        def map(self, style_name, **options):
            maps.append(("ttkbootstrap", style_name, options))

    def native_configure(style, style_name, **options):
        calls.append(("native", style_name, options))

    monkeypatch.setattr(app_module.ttk.Style, "configure", native_configure)
    monkeypatch.setattr(app_module.ttk.Style, "map", lambda _style, name, **options: maps.append(("native", name, options)))
    monkeypatch.setattr(app_module, "configure_rounded_styles", lambda *_args, **_kw: None)
    subject = SimpleNamespace(theme_style=ThemeStyle())

    BookLedgerApp._configure_style(subject)

    assert {source for source, _style_name, _options in calls} == {
        "native" if native_theme else "ttkbootstrap"
    }
    treeview = calls[0]
    assert treeview[1] == "Treeview"
    assert treeview[2] == {
        "rowheight": 30,
        "font": ("Segoe UI", 10),
        "borderwidth": 0,
    }
    inventory_tree = next(options for _source, style_name, options in calls if style_name == "Inventory.Treeview")
    surface = "#213142" if active_theme == "bootstrap-dark" else "#ffffff"
    assert inventory_tree == {
        "rowheight": 34, "font": ("Segoe UI", 10), "borderwidth": 0,
        "background": surface, "fieldbackground": surface,
        "foreground": "#edf3fa" if active_theme == "bootstrap-dark" else "#243447",
        "bordercolor": "#395064" if active_theme == "bootstrap-dark" else "#cedce6",
    }
    assert any(style_name == "Banner.TButton" for _source, style_name, _options in calls)
    assert {source for source, _name, _options in maps} == {"native" if native_theme else "ttkbootstrap"}
    assert {name for _source, name, _options in maps} == {
        "Dialog.TEntry", "Danger.Filter.Library.TButton", "Poster.TSpinbox", "Settings.TCheckbutton", "Accent.TRadiobutton",
        "Sidebar.TButton", "SidebarActive.TButton", "Banner.TButton", "Inventory.Treeview",
        "Inventory.Treeview.Heading", "Library.TCombobox", "Search.TEntry",
        "LibraryPrimary.TButton", "Library.TButton", "Dashboard.TButton", "About.Dashboard.TButton", "Settings.TNotebook.Tab",
    }
    inventory_map = next(options for _source, style_name, options in maps if style_name == "Inventory.Treeview")
    expected_selected = "#1a4752" if active_theme == "bootstrap-dark" else "#badbda"
    expected_text = "#edf3fa" if active_theme == "bootstrap-dark" else "#243447"
    spin = next(options for _, name, options in calls if name == "Poster.TSpinbox")
    assert spin["fieldbackground"] == surface
    assert spin["foreground"] == spin["arrowcolor"] == expected_text
    assert inventory_map["background"] == [("selected", expected_selected)]
    assert inventory_map["foreground"] == [("selected", expected_text)]
    assert not {name for _source, name, _options in calls} & {"TButton", "TLabel", "TFrame", "TEntry"}


def test_navigation_icons_use_uniform_larger_geometry():
    assert app_module.NAV_ICON_FRAME_SIZE == 36
    assert len(set(app_module.NAV_ICON_CONTENT_SIZES)) == 3
    assert min(app_module.NAV_ICON_CONTENT_SIZES) >= 26
    for _name, filename, _fallback in app_module.NAVIGATION_ITEMS:
        image = app_module.render_svg_icon(
            app_module.resource_path("assets", filename),
            frame_size=app_module.NAV_ICON_FRAME_SIZE,
            content_size=app_module.NAV_ICON_CONTENT_SIZES[0],
        )
        assert image is not None
        assert image.size == (36, 36)
        assert image.getbbox() is not None


def test_navigation_active_style_and_hover_animation_restore_without_layout_changes():
    class Scheduler:
        def __init__(self):
            self.jobs = {}
            self.serial = 0

        def after(self, _delay, callback):
            self.serial += 1
            self.jobs[self.serial] = callback
            return self.serial

        def after_cancel(self, job_id):
            self.jobs.pop(job_id, None)

        def finish(self):
            while self.jobs:
                job_id = next(iter(self.jobs))
                self.jobs.pop(job_id)()

    class Button:
        def __init__(self, images):
            self._nav_frame_images = images
            self._nav_frame_index = 0
            self._nav_animation_after_id = None
            self.current_image = images[0]
            self.styles = []

        def configure(self, **kwargs):
            if "image" in kwargs:
                self.current_image = kwargs["image"]
            if "style" in kwargs:
                self.styles.append(kwargs["style"])

        def winfo_exists(self):
            return True

    scheduler = Scheduler()
    images = (object(), object(), object())
    catalog = Button(images)
    settings = Button(images)
    subject = SimpleNamespace(
        after=scheduler.after,
        after_cancel=scheduler.after_cancel,
        current_page="Catalog",
        nav_buttons={"Catalog": catalog, "Settings": settings},
    )

    BookLedgerApp._update_active_navigation(subject)
    assert catalog.styles[-1] == "SidebarActive.TButton"
    assert settings.styles[-1] == "Sidebar.TButton"

    BookLedgerApp._animate_navigation_button(subject, catalog, 2)
    scheduler.finish()
    assert catalog._nav_frame_index == 2
    assert catalog.current_image is images[2]
    BookLedgerApp._animate_navigation_button(subject, catalog, 0)
    scheduler.finish()
    assert catalog._nav_frame_index == 0
    assert catalog.current_image is images[0]


def test_shop_url_save_and_logo_click_preserve_config_and_only_open_web_urls(tmp_path, monkeypatch):
    config_path = tmp_path / "config.json"
    config_path.write_text('{"other":{"keep":true}}', encoding="utf-8")
    store = AppConfigStore(config_path)

    class Value:
        def __init__(self, value=""):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    subject = SimpleNamespace(
        config_store=store,
        shop_url_var=Value("shop.example/store"),
        status_var=Value(),
        _log_event=lambda *_args, **_kwargs: None,
    )
    subject._logo_url = lambda: BookLedgerApp._logo_url(subject)
    assert BookLedgerApp._save_shop_url(subject)
    assert subject.shop_url_var.get() == "https://shop.example/store"
    saved = __import__("json").loads(config_path.read_text(encoding="utf-8"))
    assert saved["other"] == {"keep": True}
    assert saved["preferences"]["shop_url"] == "https://shop.example/store"

    opened = []
    monkeypatch.setattr(app_module.webbrowser, "open", lambda url, new: opened.append((url, new)) or True)
    assert BookLedgerApp._open_shop_link(subject)
    assert opened == [("https://shop.example/store", 2)]
    store.set(("preferences", "shop_url"), "file:///C:/Windows/system.ini")
    assert not BookLedgerApp._open_shop_link(subject)
    assert opened == [("https://shop.example/store", 2)]
    store.set(("preferences", "shop_url"), "")
    assert not BookLedgerApp._open_shop_link(subject)


def test_custom_shop_logo_selection_is_saved_as_a_relative_portable_asset(tmp_path, monkeypatch):
    source = tmp_path / "shop.png"
    Image.new("RGBA", (1400, 700), (30, 90, 160, 255)).save(source)
    data = tmp_path / "portable" / "data"
    store = AppConfigStore(tmp_path / "portable" / "config.json")
    selected = [str(source)]
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **_kwargs: selected[0])

    class Status:
        def set(self, _value):
            pass

    subject = SimpleNamespace(
        paths=SimpleNamespace(data=data, assets=data / "assets"),
        config_store=store,
        status_var=Status(),
        _refresh_brand_logo=lambda: None,
        _log_event=lambda *_args, **_kwargs: None,
    )

    assert BookLedgerApp._change_shop_logo(subject)
    first_reference = store.get(("preferences", "shop_logo_path"))
    assert first_reference.startswith("assets/shop-logo-") and first_reference.endswith(".png")
    first_path = data / first_reference
    assert first_path.is_file()
    with Image.open(first_path) as image:
        assert image.size == (1024, 512)

    replacement = tmp_path / "replacement.jpg"
    Image.new("RGB", (300, 900), "orange").save(replacement)
    selected[0] = str(replacement)
    assert BookLedgerApp._change_shop_logo(subject)
    second_reference = store.get(("preferences", "shop_logo_path"))
    assert second_reference != first_reference
    assert (data / second_reference).is_file()
    assert not first_path.exists()


def test_clear_shop_logo_leaves_reserved_area_blank_and_removes_managed_asset(tmp_path, monkeypatch):
    data = tmp_path / "data"
    assets = data / "assets"
    assets.mkdir(parents=True)
    custom_logo = assets / "shop-logo-2e720614474dd67a3196.png"
    Image.new("RGB", (100, 50), "blue").save(custom_logo)
    config_path = tmp_path / "config.json"
    store = AppConfigStore(config_path)
    store.set(("preferences", "shop_logo_path"), f"assets/{custom_logo.name}")
    refreshes = []

    class Status:
        def set(self, _value):
            pass

    subject = SimpleNamespace(
        config_store=store,
        paths=SimpleNamespace(data=data),
        status_var=Status(),
        _refresh_brand_logo=lambda: refreshes.append(True),
        _log_event=lambda *_args, **_kwargs: None,
    )

    assert BookLedgerApp._clear_shop_logo(subject)
    assert refreshes == [True]
    assert not custom_logo.exists()
    assert AppConfigStore(config_path).get(("preferences", "shop_logo_path"), "") == ""

    loaded_sizes = []
    monkeypatch.setattr(app_module.ImageTk, "PhotoImage", lambda image, master: loaded_sizes.append(image.size) or object())
    subject.config_store = AppConfigStore(config_path)
    label_state = {"image": None, "manager": ""}
    subject.brand_logo_label = SimpleNamespace(
        configure=lambda **kwargs: label_state.update(kwargs),
        pack_forget=lambda: label_state.update(manager=""),
        pack=lambda **_kwargs: label_state.update(manager="pack"),
        winfo_manager=lambda: label_state["manager"],
    )
    BookLedgerApp._refresh_brand_logo(subject)
    assert loaded_sizes == []
    assert label_state["image"] == ""
    assert label_state["manager"] == "pack"


def test_clear_shop_link_persists_across_restart_and_sidebar_logo_does_not_open_browser(tmp_path, monkeypatch):
    config_path = tmp_path / "config.json"
    store = AppConfigStore(config_path)
    store.set(("preferences", "shop_url"), "https://shop.example/books")

    class Value:
        def __init__(self, value):
            self.value = value

        def get(self):
            return self.value

        def set(self, value):
            self.value = value

    class Status:
        def set(self, _value):
            pass

    subject = SimpleNamespace(config_store=store, shop_url_var=Value("https://shop.example/books"), status_var=Status(), _log_event=lambda *_args, **_kwargs: None)
    assert BookLedgerApp._clear_shop_url(subject)
    assert subject.shop_url_var.get() == ""
    restarted = SimpleNamespace(config_store=AppConfigStore(config_path), status_var=Status())
    restarted._logo_url = lambda: BookLedgerApp._logo_url(restarted)
    assert restarted._logo_url() == ""
    opened = []
    monkeypatch.setattr(app_module.webbrowser, "open", lambda *args, **kwargs: opened.append((args, kwargs)) or True)
    assert not BookLedgerApp._open_shop_link(restarted)
    assert opened == []


@pytest.mark.parametrize("kind,key", [("genre", "genres"), ("location", "locations"), ("format", "formats")])
def test_preference_list_drag_order_persists_independently(kind, key):
    class Row:
        def __init__(self, top):
            self.top = top
            self.row = None

        def winfo_rooty(self):
            return self.top

        def winfo_height(self):
            return 10

        def grid_configure(self, **kwargs):
            self.row = kwargs["row"]

    class Status:
        def set(self, _value):
            pass

    class Config:
        def __init__(self):
            self.saved = None

        def set(self, path, value):
            self.saved = (path, list(value))

    values = ["First", "Second", "Third"]
    rows = {value: Row(index * 10) for index, value in enumerate(values)}
    app = SimpleNamespace(
        _value_drag=(kind, "First"),
        _value_list_editors={kind: {"rows": rows, "values": values.copy(), "status": Status(), "title": kind.title()}},
        config_store=Config(),
        _log_event=lambda *_args, **_kwargs: None,
    )
    app._reorder_value_rows = lambda selected_kind, ordered: BookLedgerApp._reorder_value_rows(app, selected_kind, ordered)
    BookLedgerApp._value_drag_motion(app, SimpleNamespace(y_root=24))
    assert app._value_list_editors[kind]["values"] == ["Second", "First", "Third"]
    BookLedgerApp._value_drag_end(app)
    assert app.config_store.saved == (("preferences", key), ["Second", "First", "Third"])


def test_poster_creation_uses_stable_parent_and_shows_filename(tmp_path, monkeypatch):
    from bookledger.ui.poster_designer import PosterDesigner

    class Parent:
        def winfo_exists(self):
            return True

    output = tmp_path / "BL-000007.png"
    saved = []
    dialogs = []
    class Service:
        def list_templates(self):
            return [{"id": 1, "background_ref": "assets/template_background_1.png", "elements": []}]

        def resolve_background(self, _reference):
            return tmp_path / "background.png"

        def export(self, *_args, **_kwargs):
            output.write_bytes(b"png")
            saved.append(output)
            return output

    parent = Parent()
    designer = SimpleNamespace(
        _dialog_parent=parent,
        on_activity=None,
        catalog=SimpleNamespace(get_copy=lambda _copy_id: {"copy_id": 7, "copy_code": "BL-000007", "title": "Book"}),
        config_store=SimpleNamespace(get=lambda _path: 1),
        service=Service(), paths=SimpleNamespace(posters=tmp_path),
        status=SimpleNamespace(set=lambda _value: None),
        _show_dialog=PosterDesigner._show_dialog,
    )
    monkeypatch.setattr("bookledger.ui.poster_designer.messagebox.showinfo", lambda title, message, **kwargs: dialogs.append((title, message, kwargs["parent"])))
    PosterDesigner.create_poster(designer, 7)
    assert saved == [output]
    assert dialogs[0][0] == "Poster created"
    assert output.name in dialogs[0][1]
    assert dialogs[0][2] is parent


def test_open_poster_folder_creates_and_opens_the_centralized_directory(tmp_path):
    posters = tmp_path / "data" / "posters"
    opened = []
    app = SimpleNamespace(paths=SimpleNamespace(data=posters.parent, posters=posters), _open_path=lambda path: opened.append(path) or True)
    assert BookLedgerApp._open_poster_folder(app)
    assert posters.is_dir()
    assert opened == [posters]


def test_purge_resets_config_closes_logging_and_reinitializes_application(tmp_path, monkeypatch):
    from bookledger.ui import dialogs as simpledialog
    from bookledger.paths import AppPaths
    from bookledger.db.database import Database
    from bookledger.services.lifecycle import CopyLifecycleService

    paths = AppPaths(tmp_path / "BookLedger")
    paths.prepare()
    db = Database(paths.database)
    fallback = tmp_path / "profile" / "BookLedger" / "config.json"
    config = AppConfigStore(paths.provider_config, fallback)
    config.set(("api_keys", "google_books"), "purge-secret")
    config.set(("preferences", "shop_url"), "https://example.invalid/shop")
    paths.log_file.write_text("previous activity", encoding="utf-8")
    actions = []

    confirmations = []
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda title, message, **_kwargs: confirmations.append((title, message)) or True)
    monkeypatch.setattr(simpledialog, "askstring", lambda *_args, **_kwargs: "PURGE")
    monkeypatch.setattr(app_module.messagebox, "showerror", lambda *_args, **_kwargs: pytest.fail("purge should complete"))
    subject = SimpleNamespace(
        paths=paths, db=db, config_store=config, lifecycle=CopyLifecycleService(db, paths.data),
        _logging_enabled=True, _configure_optional_logging=lambda enabled: actions.append(("logging", enabled)) or "",
        _log_event=lambda event, **_kwargs: actions.append(("event", event)),
        status_var=SimpleNamespace(set=lambda value: actions.append(("status", value))),
        show_page=lambda name: actions.append(("page", name)),
        _load_google_books_key=lambda: "",
    )

    BookLedgerApp.purge_data(subject)

    assert not paths.log_file.exists()
    assert paths.provider_config.is_file()
    assert subject.config_store.get(("api_keys", "google_books")) == ""
    assert subject.config_store.get(("preferences", "shop_url"), "") == ""
    assert subject.currency == "PHP"
    assert subject.config_store.get(("preferences", "currency"), "PHP") == "PHP"
    with subject.db.connect() as conn:
        assert conn.execute("SELECT currency FROM currency_state WHERE id=1").fetchone()[0] == "PHP"
    assert subject.config_store.get(("logging", "enabled")) is False
    assert subject.catalog.counts()["Total copies"] == 0
    assert subject.posters.list_templates() == []
    assert subject._logging_enabled is False
    assert "settings" in confirmations[0][1].casefold()
    assert "reset" in confirmations[0][1].casefold()
    assert actions[:2] == [("event", "purge_started"), ("logging", False)]
    assert ("page", "Dashboard") in actions


def test_sold_copy_context_menu_disables_create_poster(monkeypatch):
    class Menu:
        def __init__(self, *_args, **_kwargs):
            self.commands = []

        def add_command(self, **kwargs):
            self.commands.append(kwargs)

        def tk_popup(self, *_args):
            pass

        def grab_release(self):
            pass

    menu = Menu()
    monkeypatch.setattr(app_module.tk, "Menu", lambda *_args, **_kwargs: menu)
    subject = SimpleNamespace(
        _surface="white", _foreground="black", _muted="gray",
        catalog=SimpleNamespace(get_copy=lambda _copy_id: {"copy_id": 7, "status": "Sold"}),
        status_var=SimpleNamespace(set=lambda _value: None),
    )

    BookLedgerApp.show_copy_context_menu(subject, 7, 10, 20)

    create_poster = next(command for command in menu.commands if command["label"] == "Create Poster")
    assert create_poster["state"] == "disabled"


def test_create_poster_callback_does_not_use_settings_page_widget(monkeypatch):
    calls = []
    monkeypatch.setattr(app_module, "create_poster_for_copy", lambda parent, **kwargs: calls.append((parent, kwargs)) or "saved.png")
    app = SimpleNamespace(
        posters=object(), catalog=object(), paths=object(), config_store=object(),
        _log_event=lambda event, **details: None,
        poster_designer=SimpleNamespace(create_poster=lambda *_args: pytest.fail("stale Settings widget must not be used")),
    )
    assert BookLedgerApp._create_poster(app, 12) == "saved.png"
    assert calls[0][0] is app
    assert calls[0][1]["copy_id"] == 12


@pytest.mark.parametrize("logo_state", ["missing", "unreadable"])
def test_missing_or_unreadable_custom_logo_leaves_reserved_area_blank(tmp_path, monkeypatch, logo_state):

    class LogoLabel:
        def __init__(self):
            self.options = {}
            self.manager = ""

        def configure(self, **options):
            self.options.update(options)

        def pack_forget(self):
            self.manager = ""

        def pack(self, **_options):
            self.manager = "pack"

        def winfo_manager(self):
            return self.manager

    loaded_sizes = []
    monkeypatch.setattr(app_module.ImageTk, "PhotoImage", lambda image, master: loaded_sizes.append(image.size) or object())
    data = tmp_path / "data"
    subject = SimpleNamespace(
        config_store=AppConfigStore(tmp_path / "config.json"),
        paths=SimpleNamespace(data=data),
        brand_logo_label=LogoLabel(),
    )
    if logo_state == "unreadable":
        broken_asset = data / "assets" / "shop-logo-broken.png"
        broken_asset.parent.mkdir(parents=True)
        broken_asset.write_bytes(b"not an image")
        reference = "assets/shop-logo-broken.png"
    else:
        reference = "assets/missing-logo.png"
    subject.config_store.set(("preferences", "shop_logo_path"), reference)

    BookLedgerApp._refresh_brand_logo(subject)

    assert loaded_sizes == []
    assert subject.brand_logo_label.manager == "pack"
    assert subject.brand_logo_label.options["image"] == ""


def test_configured_shop_logo_is_displayed_from_managed_storage(tmp_path, monkeypatch):
    data = tmp_path / "data"
    logo_path = data / "assets" / "shop-logo-user.png"
    logo_path.parent.mkdir(parents=True)
    Image.new("RGBA", (352, 132), (20, 80, 120, 255)).save(logo_path)
    store = AppConfigStore(tmp_path / "config.json")
    store.set(("preferences", "shop_logo_path"), "assets/shop-logo-user.png")
    loaded_sizes = []
    image_ref = object()
    monkeypatch.setattr(
        app_module.ImageTk,
        "PhotoImage",
        lambda image, master: loaded_sizes.append(image.size) or image_ref,
    )
    label_state = {"image": None, "manager": ""}
    def configure(**options):
        label_state["image"] = options.get("image")
    def pack(**_options):
        label_state["manager"] = "pack"
    label = SimpleNamespace(
        configure=configure,
        pack_forget=lambda: label_state.update(manager=""),
        pack=pack,
        winfo_manager=lambda: label_state["manager"],
    )
    subject = SimpleNamespace(
        config_store=store,
        paths=SimpleNamespace(data=data),
        brand_logo_label=label,
    )

    BookLedgerApp._refresh_brand_logo(subject)

    assert loaded_sizes == [(176, 66)]
    assert label_state["image"] is image_ref
    assert label_state["manager"] == "pack"


def test_status_menu_prompts_only_for_not_for_sale_or_sold_departures(monkeypatch):
    prompts = []
    actions = []
    row = {"copy_id": 42, "copy_code": "BL-000042", "title": "A Book", "status": "Available"}
    subject = SimpleNamespace(
        catalog=SimpleNamespace(
            get_copy=lambda _copy_id: dict(row),
            status_change_requires_confirmation=app_module.CatalogService.status_change_requires_confirmation,
            change_status=lambda copy_id, status: actions.append((copy_id, status)),
        ),
        status_var=SimpleNamespace(set=lambda _text: None),
        _after_save=lambda message: actions.append(message),
    )
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *args, **kwargs: prompts.append(args) or False)
    BookLedgerApp._change_copy_status(subject, 42, "Listed")
    assert prompts == []
    assert actions[0] == (42, "Listed")

    actions.clear()
    row["status"] = "Not for Sale"
    BookLedgerApp._change_copy_status(subject, 42, "Available")
    assert len(prompts) == 1
    assert actions == []


def test_cancelling_sold_status_change_explains_sale_void_and_preserves_state(monkeypatch):
    changes = []
    row = {"copy_code": "BL-000042", "title": "A Book", "status": "Sold"}
    subject = SimpleNamespace(
        catalog=SimpleNamespace(
            get_copy=lambda _copy_id: row,
            status_change_requires_confirmation=app_module.CatalogService.status_change_requires_confirmation,
            change_status=lambda copy_id, status, **kwargs: changes.append((copy_id, status, kwargs)),
        ),
        status_var=SimpleNamespace(set=lambda _message: None),
        _after_save=lambda _message: None,
        _ask_sale_void_reason=lambda _row, _status: None,
    )
    monkeypatch.setattr(BookLedgerApp, "_ask_sale_void_reason", lambda *_args: None)

    BookLedgerApp._change_copy_status(subject, 42, "Available")

    assert changes == []
    assert row["status"] == "Sold"


def test_confirmed_sold_status_change_invokes_atomic_service(monkeypatch):
    changes = []
    subject = SimpleNamespace(
        catalog=SimpleNamespace(
            get_copy=lambda _copy_id: {"copy_code": "BL-000042", "title": "A Book", "status": "Sold"},
            status_change_requires_confirmation=app_module.CatalogService.status_change_requires_confirmation,
            change_status=lambda copy_id, status, **kwargs: changes.append((copy_id, status, kwargs)),
        ),
        _after_save=lambda _message: None,
        _ask_sale_void_reason=lambda _row, _status: "Returned Order",
    )
    monkeypatch.setattr(BookLedgerApp, "_ask_sale_void_reason", lambda *_args: "Returned Order")

    BookLedgerApp._change_copy_status(subject, 42, "Listed")

    assert changes == [(42, "Listed", {"void_reason": "Returned Order"})]


def test_view_details_formats_complete_sale_and_void_log_without_fabricating_active_void_data():
    subject = SimpleNamespace(money=lambda amount: f"PHP {amount}")
    history = [
        {"sale_id": 101, "sale_date": "2026-10-19", "price_minor": 12000, "voided_at": "2026-10-20T12:00:00Z", "void_reason": "Cancelled Order"},
        {"sale_id": 102, "sale_date": "2026-10-21", "price_minor": 15000, "voided_at": None, "void_reason": None},
    ]

    rendered = BookLedgerApp._sale_history_text(subject, history)

    assert "Sale 1 — Voided" in rendered
    assert "Transaction ID: 101" in rendered
    assert "Sale Voided: 2026-10-20T12:00:00Z" in rendered
    assert "Reason: Cancelled Order" in rendered
    assert "Original Price: PHP 12000" in rendered
    assert "Sale 2 — Completed" in rendered
    assert "Date Sold: 2026-10-21" in rendered
    assert "Original Price: PHP 15000" in rendered
    assert "Sale Voided:" not in rendered.split("Sale 2 — Completed", 1)[1]


def test_delete_confirmation_moves_selected_copy_to_trash(monkeypatch):
    confirmations = []
    deleted = []
    refreshed = []
    subject = SimpleNamespace(
        catalog=SimpleNamespace(get_copy=lambda _copy_id: {"copy_code": "BL-000042", "title": "A Book"}),
        lifecycle=SimpleNamespace(trash_copy=lambda copy_id: deleted.append(copy_id)),
        status_var=SimpleNamespace(set=lambda message: refreshed.append(message)),
        _after_save=lambda message: refreshed.append(message),
        _log_event=lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *args, **kwargs: confirmations.append(args) or True)
    BookLedgerApp._confirm_delete(subject, 42)
    assert "BL-000042" in confirmations[0][1]
    assert deleted == [42]


def test_backup_restore_logs_verification_restore_and_user_cancel(monkeypatch, tmp_path):
    events = []
    refreshed = []
    subject = SimpleNamespace(
        paths=SimpleNamespace(backups=tmp_path),
        backups=SimpleNamespace(
            verify_archive=lambda _path: (True, "verified"),
            restore_backup=lambda _path: tmp_path / "recovery.zip",
        ),
        status_var=SimpleNamespace(set=lambda value: refreshed.append(value)),
        refresh_current=lambda: refreshed.append("refreshed"),
        _log_event=lambda event, **details: events.append((event, details)),
    )
    monkeypatch.setattr(app_module.filedialog, "askopenfilename", lambda **_kwargs: str(tmp_path / "private-name.zip"))
    prompts = iter((True, False))
    monkeypatch.setattr(app_module.messagebox, "askyesno", lambda *_args, **_kwargs: next(prompts))
    monkeypatch.setattr(app_module.messagebox, "showinfo", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(app_module.messagebox, "showerror", lambda *_args, **_kwargs: None)

    BookLedgerApp.restore_backup(subject)
    assert [event for event, _details in events] == ["backup_verified", "backup_restored"]
    assert "private-name.zip" not in repr(events)
    assert refreshed == ["Restored backup: private-name.zip", "refreshed"]

    events.clear()
    BookLedgerApp.restore_backup(subject)
    assert [event for event, _details in events] == ["backup_verified"]

    events.clear()
    subject.backups.verify_archive = lambda _path: (False, "bad archive")
    BookLedgerApp.restore_backup(subject)
    assert [event for event, _details in events] == ["backup_verification_failed"]
