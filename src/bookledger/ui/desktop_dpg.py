"""Dear PyGui desktop workspace. Existing library services remain authoritative."""

from datetime import date
from array import array

import dearpygui.dearpygui as dpg
from PIL import Image

from bookledger import __version__
from bookledger.config import COPY_STATUSES, BOOK_CONDITIONS
from bookledger.resources import render_svg_icon, resource_path
from bookledger.ui.catalog_text import combined_title
from bookledger.ui import desktop_presentation as presentation
from bookledger.ui.desktop_presentation import (
    NAVIGATION_ITEMS,
    ABOUT_GUIDE_PAGES,
    ACCENTS,
)
from bookledger.ui import dpg_catalog as cr
from bookledger.ui.dpg_window import client_size
from bookledger.ui.desktop_workflows import DesktopWorkflows

PAGES = (
    "Dashboard",
    "Catalog",
    "Inventory",
    "Acquisitions",
    "Sale History",
    "Reports",
    "Settings",
    "About",
    "Update",
)
TABS = (
    "Mobile App Setup",
    "Metadata Sources",
    "API Management",
    "Storage and Backup",
    "Poster Setup",
    "Preferences",
)
FIELDS = (
    "copy_code",
    "copy_number",
    "title",
    "author",
    "genre",
    "format",
    "condition",
    "location",
    "display_price_minor",
    "status",
)
HEADINGS = (
    "Copy ID",
    "Copy #",
    "Title",
    "Author",
    "Genre",
    "Format",
    "Condition",
    "Location",
    "Price",
    "Status",
)


class DesktopApp(DesktopWorkflows, cr.Catalog):
    def __init__(self, session):
        self.ready = False
        self.page = "Catalog"
        self.selected = None
        self.inventory_key = "title"
        self.inventory_reverse = False
        self.sale_key = None
        self.sale_reverse = False
        self.about_index = 0
        self.report_view = "Monthly Revenue"
        self.report_month = date.today().replace(day=1)

        self.session = session
        super().__init__(
            session.catalog,
            session.paths.data,
            appearance="Dark" if session._active_theme == "bootstrap-dark" else "Light",
        )
        self.ready = True
        self.collapsed = False
        with dpg.font_registry():
            self.metric_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 29)
            self.section_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 20)
        with dpg.texture_registry():
            im = Image.open(resource_path("assets", "banner.png")).convert("RGBA")
            im.thumbnail((186, 62))
            values = array("f", [x / 255 for x in im.tobytes()])
            self.banner_size = im.size
            self.banner = dpg.add_static_texture(im.width, im.height, values)
            self.icons = {}
            for name, file, _ in NAVIGATION_ITEMS:
                mask = render_svg_icon(
                    resource_path("assets", file), frame_size=28, content_size=24
                )
                if mask is not None:
                    mask = mask.convert("RGBA")
                    icon = Image.new("RGBA", mask.size, "white")
                    icon.putalpha(mask.getchannel("A"))
                    self.icons[name] = dpg.add_static_texture(
                        icon.width,
                        icon.height,
                        array("f", [v / 255 for v in icon.tobytes()]),
                    )
        dpg.delete_item("sidebar")
        dpg.add_child_window(
            parent="main",
            tag="sidebar",
            pos=(0, 0),
            width=210,
            height=850,
            border=False,
            no_scrollbar=True,
            no_scroll_with_mouse=True,
        )
        with dpg.theme() as self.sidebar_theme:
            with dpg.theme_component(dpg.mvChildWindow):
                dpg.add_theme_color(dpg.mvThemeCol_ChildBg, cr.SIDEBAR)
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
        dpg.bind_item_theme("sidebar", self.sidebar_theme)
        dpg.add_text(
            "Not Paired",
            parent="sidebar",
            tag="pairing-footer",
            pos=(10, 825),
            color=(225, 240, 250, 255),
        )
        dpg.add_image_button(
            self.banner,
            parent="sidebar",
            tag="brand",
            width=self.banner_size[0],
            height=self.banner_size[1],
            pos=(10, 10),
            callback=lambda: self.session._open_github(),
        )
        for i, p in enumerate(PAGES):
            dpg.add_button(
                label=p,
                tag="nav-" + p,
                parent="sidebar",
                width=186,
                height=43,
                pos=(12, 85 + i * 50),
                callback=lambda s, a, u: self.show(u),
                user_data=p,
            )
            if p in self.icons:
                dpg.add_image_button(
                    self.icons[p],
                    parent="sidebar",
                    tag="nav-icon-" + p,
                    width=28,
                    height=28,
                    pos=(18, 85 + i * 50 + 7),
                    callback=lambda s, a, u: self.show(u),
                    user_data=p,
                )
        with dpg.theme() as self.nav_normal:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_Button, cr.SIDEBAR)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, cr.TEAL)
                dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_style(dpg.mvStyleVar_ButtonTextAlign, 0, 0.5)
        with dpg.theme() as self.nav_active:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_Button, cr.TEAL)
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, cr.TEAL)
                dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_style(dpg.mvStyleVar_ButtonTextAlign, 0, 0.5)
        dpg.add_button(
            label="<<",
            tag="collapse",
            parent="main",
            width=40,
            pos=(228, 23),
            callback=self.collapse,
        )
        dpg.add_button(
            label="+ Add Book",
            tag="add",
            parent="main",
            width=125,
            callback=lambda: self.workflow("add"),
        )
        dpg.add_button(
            label="Edit Selected",
            tag="edit",
            parent="main",
            width=125,
            callback=lambda: self.workflow("edit", self.selected),
        )
        dpg.add_child_window(
            tag="body",
            parent="main",
            border=False,
            width=1000,
            height=700,
            pos=(228, 75),
        )
        dpg.add_child_window(
            tag="dash-top",
            parent="main",
            border=False,
            no_scrollbar=True,
            width=1000,
            height=190,
            pos=(228, 75),
        )
        dpg.add_child_window(
            tag="dash-bottom",
            parent="main",
            border=False,
            no_scrollbar=True,
            width=1000,
            height=80,
            pos=(228, 730),
        )
        with dpg.item_handler_registry(tag="inventory-row-handlers"):
            dpg.add_item_clicked_handler(
                button=dpg.mvMouseButton_Right, callback=self.inventory_context
            )
            dpg.add_item_double_clicked_handler(
                button=dpg.mvMouseButton_Left, callback=self.inventory_double
            )
        with dpg.handler_registry():
            dpg.add_mouse_click_handler(
                button=dpg.mvMouseButton_Right, callback=self.right_click
            )
            dpg.add_mouse_double_click_handler(
                button=dpg.mvMouseButton_Left, callback=self.double_click
            )
            dpg.add_mouse_click_handler(
                button=dpg.mvMouseButton_Left, callback=self.poster_down
            )
            dpg.add_mouse_drag_handler(
                button=dpg.mvMouseButton_Left, callback=self.poster_move
            )
            dpg.add_mouse_release_handler(
                button=dpg.mvMouseButton_Left, callback=self.poster_up
            )
            dpg.add_key_press_handler(key=dpg.mvKey_Escape, callback=self.escape)
            dpg.add_key_press_handler(
                key=dpg.mvKey_F5, callback=lambda: self.show(self.page)
            )
            dpg.add_key_press_handler(
                key=dpg.mvKey_N, callback=lambda: self.shortcut("n")
            )
            dpg.add_key_press_handler(
                key=dpg.mvKey_F, callback=lambda: self.shortcut("f")
            )
        self.layout_size = None
        self.show("Dashboard")

    def list_copies(
        self, search="", genre="All", condition="All", location="All", status="All"
    ):
        return self.session.catalog.list_copies(
            search, status, genre, condition, location
        )

    def collapse(self):
        self.collapsed = not self.collapsed
        self.layout_size = None
        self._shell_layout()

    def _shell_layout(self):
        if not self.ready:
            return super()._shell_layout()
        w, h = client_size(self.hwnd)
        if self.layout_size == (w, h):
            return
        self.layout_size = (w, h)
        sw = 68 if self.collapsed else 210
        x = sw + 18
        bw = w - x - 18
        dpg.configure_item("sidebar", width=sw, height=h)
        dpg.configure_item("pairing-footer", pos=(10, h - 25), show=not self.collapsed)
        dpg.configure_item("brand", show=not self.collapsed)
        for i, p in enumerate(PAGES):
            yy = 85 + i * 50
            if p in self.icons:
                dpg.configure_item("nav-icon-" + p, pos=(18, yy + 7), show=True)
                dpg.bind_item_theme(
                    "nav-icon-" + p,
                    self.nav_active if p == self.page else self.nav_normal,
                )
            dpg.configure_item(
                "nav-" + p,
                label=p if not self.collapsed else p[:1],
                width=44 if self.collapsed else sw - 60,
                pos=(12 if self.collapsed else 50, yy),
                show=not self.collapsed or p not in self.icons,
            )
            dpg.bind_item_theme(
                "nav-" + p, self.nav_active if p == self.page else self.nav_normal
            )
        dpg.configure_item(
            "collapse", pos=(x, 23), label=">>" if self.collapsed else "<<"
        )
        dpg.configure_item("heading", pos=(x + 54, 20))
        dpg.configure_item("search", pos=(w - 270, 23), width=248)
        for tag, off in (("add", 145), ("refresh", 255), ("edit", 386)):
            dpg.configure_item(tag, pos=(w - off, 76))
        avail = max(260, bw - (220 if self.page == "Catalog" else 74))
        off = x
        for k, f in zip(
            ("genre", "condition", "location", "status"), (0.28, 0.23, 0.24, 0.25)
        ):
            width = int(avail * f)
            dpg.configure_item(k + "-label", pos=(off, 125))
            dpg.configure_item(k, pos=(off, 145), width=max(55, width - 6))
            off += width
        dpg.configure_item("clear", pos=(off, 145), width=50)
        dpg.configure_item("sort-label", pos=(off + 57, 125))
        dpg.configure_item("sort", pos=(off + 57, 145), width=max(60, w - off - 125))
        dpg.configure_item("direction", pos=(w - 62, 145), width=42)
        dpg.configure_item("count", pos=(x, h - 27))
        dpg.configure_item("version-label", pos=(w - 165, h - 27))
        dpg.configure_item(
            "body",
            pos=(x, 185 if self.page == "Inventory" else 75),
            width=bw,
            height=max(100, h - (218 if self.page == "Inventory" else 108)),
        )
        dpg.configure_item("dash-top", pos=(x, 75), width=bw, height=190)
        dpg.configure_item("dash-bottom", pos=(x, h - 123), width=bw, height=98)
        dpg.configure_item(
            "grid",
            pos=(x, 265 if self.page == "Dashboard" else 185),
            width=bw,
            height=max(100, h - (395 if self.page == "Dashboard" else 218)),
        )
        self.layout_dirty = True

    def show(self, page):
        self.close_context()
        self.page = page
        self.selected = None
        for cid in tuple(self.cards):
            self._remove(cid)
        self.drawlist_size = None
        self.visual_key = None
        self.layout_dirty = True
        self.layout_size = None
        dpg.delete_item("body", children_only=True)
        old = getattr(self, "poster_scene_texture", None)
        if old is not None and dpg.does_item_exist(old):
            dpg.delete_item(old)
        self.poster_scene_texture = None
        self.poster_drag = None
        dpg.set_value("heading", page)
        dpg.set_value("version-label", "Version " + __version__)
        if dpg.does_item_exist("catalog-subtitle"):
            dpg.configure_item("catalog-subtitle", show=page == "Catalog")
        grid = page in ("Dashboard", "Catalog")
        dpg.configure_item("grid", show=grid)
        dpg.configure_item("body", show=not grid)
        for t in ("dash-top", "dash-bottom"):
            dpg.configure_item(t, show=page == "Dashboard")
        dpg.configure_item("search", show=page not in ("Settings", "About", "Update"))
        for t in (
            "genre",
            "genre-label",
            "condition",
            "condition-label",
            "location",
            "location-label",
            "status",
            "status-label",
            "clear",
            "sort",
            "sort-label",
            "direction",
            "add",
            "refresh",
            "edit",
        ):
            visible = page in ("Catalog", "Inventory")
            if t in ("sort", "sort-label", "direction"):
                visible = page == "Catalog"
            if t == "edit":
                visible = page == "Inventory"
            dpg.configure_item(t, show=visible)
        self._shell_layout()
        if page == "Dashboard":
            self.dashboard()
        elif page in ("Catalog", "Inventory"):
            for k, items in (
                ("genre", self.session.catalog.list_genres()),
                ("location", self.session.catalog.list_locations()),
                ("condition", BOOK_CONDITIONS),
                ("status", COPY_STATUSES),
            ):
                dpg.configure_item(k, items=["All", *items])
                if dpg.get_value(k) not in ("All", *items):
                    dpg.set_value(k, "All")
            self._query()
        elif page == "Acquisitions":
            self.acquisitions()
        elif page == "Sale History":
            self.sales()
        elif page == "Reports":
            self.reports()
        elif page == "Settings":
            self.settings()
        elif page == "About":
            self.about()
        else:
            self.update_page()
        if grid:
            dpg.set_y_scroll("grid", 0)

    def _query(self, *_):
        if not self.ready:
            return super()._query()
        if self.page not in ("Inventory", "Catalog"):
            self.show("Catalog")
            return
        rows = self.list_copies(
            dpg.get_value("search"),
            dpg.get_value("genre"),
            dpg.get_value("condition"),
            dpg.get_value("location"),
            dpg.get_value("status"),
        )
        if self.page == "Catalog":
            self.rows = presentation._catalog_sort_rows(
                rows, dpg.get_value("sort"), self.descending
            )
            self.layout_dirty = True
            dpg.set_y_scroll("grid", 0)
        else:
            self.rows = presentation._sold_last_sort(
                rows, lambda r: r[self.inventory_key] or "", self.inventory_reverse
            )
            if self.selected not in {r["copy_id"] for r in self.rows}:
                self.selected = None
            self.inventory()
        dpg.set_value("count", f"{len(self.rows)} physical copy/copies shown")

    def _refresh(self, *_):
        if self.ready:
            self.show(self.page)
        else:
            super()._refresh()

    def shortcut(self, key):
        if dpg.is_key_down(dpg.mvKey_Control):
            if key == "f":
                if self.page in ("Settings", "About", "Update"):
                    self.show("Catalog")
                dpg.focus_item("search")
            else:
                self.workflow("add")

    def _needs_layout(self):
        return (
            not self.ready or self.page in ("Catalog", "Dashboard")
        ) and super()._needs_layout()

    def frame(self):
        if self.ready:
            self.poll_workflows()
        if not self.ready or self.page in ("Catalog", "Dashboard"):
            super().frame()
        else:
            self.pacer.wait(active=False)
            dpg.run_callbacks(dpg.get_callback_queue() or [])
            self._shell_layout()
            dpg.render_dearpygui_frame()

    def heading(self, title, parent):
        tag = dpg.add_text(
            title,
            parent=parent,
            color=cr.rgb(
                ACCENTS[self.session._accent_name][
                    2 if self.appearance == "Dark" else 1
                ]
            ),
        )
        dpg.bind_item_font(tag, self.section_font)

    def metric_row(self, parent, items):
        with dpg.table(
            parent=parent, header_row=False, policy=dpg.mvTable_SizingStretchProp
        ):
            for _ in items:
                dpg.add_table_column()
            with dpg.table_row():
                for label, value in items:
                    with dpg.group():
                        dpg.add_text(label)
                        m = dpg.add_text(
                            str(value),
                            color=cr.rgb(
                                ACCENTS[self.session._accent_name][
                                    2 if self.appearance == "Dark" else 1
                                ]
                            ),
                        )
                        dpg.bind_item_font(m, self.metric_font)

    def dashboard(self):
        for t in ("dash-top", "dash-bottom"):
            dpg.delete_item(t, children_only=True)
        counts = self.session.catalog.counts()
        self.rows, today, week, month, year = self.session.catalog.dashboard_additions()
        self.metric_row(
            "dash-top",
            [
                (a, counts.get(b, 0))
                for a, b in (
                    ("Total Copies", "Total copies"),
                    ("Distinct Titles", "Distinct Titles"),
                    ("Available", "Available"),
                    ("Listed", "Listed"),
                    ("Not for Sale", "Not for Sale"),
                    ("Sold", "Sold"),
                )
            ],
        )
        self.heading("Quick actions", "dash-top")
        with dpg.group(parent="dash-top", horizontal=True):
            for name, callback in (
                ("+ Add a Book", lambda: self.workflow("add")),
                ("Open Catalog", lambda: self.show("Catalog")),
                ("Open Poster Folder", self.session._open_poster_folder),
                ("Back Up Now", lambda: self.workflow("backup")),
            ):
                dpg.add_button(label=name, width=150, callback=callback)
        self.heading("Recently Added Books", "dash-top")
        self.heading("Acquisition summary", "dash-bottom")
        self.metric_row(
            "dash-bottom",
            list(
                zip(
                    (
                        "Added today",
                        "Added this week",
                        "Added this month",
                        "Added this year",
                    ),
                    (today, week, month, year),
                )
            ),
        )
        dpg.set_value(
            "count", f"{counts.get('Total copies', 0)} physical copy/copies shown"
        )

    def inventory(self):
        dpg.delete_item("body", children_only=True)
        with dpg.table(
            parent="body",
            header_row=True,
            sortable=True,
            resizable=True,
            scrollX=True,
            scrollY=True,
            height=-1,
            clipper=True,
            borders_innerH=True,
            row_background=True,
            policy=dpg.mvTable_SizingFixedFit,
            callback=self.sort_inventory,
            tag="inventory-table",
        ):
            for field, label, width in zip(
                FIELDS, HEADINGS, (100, 72, 210, 145, 120, 105, 105, 115, 110, 112)
            ):
                if field == "display_price_minor":
                    label = f"Price ({self.session.currency})"
                dpg.add_table_column(
                    label=label,
                    width_fixed=True,
                    init_width_or_weight=width,
                    user_data=field,
                    default_sort=field == self.inventory_key,
                    prefer_sort_descending=field == self.inventory_key
                    and self.inventory_reverse,
                )
            for row in self.rows:
                with dpg.table_row():
                    rid = dpg.add_selectable(
                        label=row["copy_code"],
                        span_columns=True,
                        default_value=self.selected == row["copy_id"],
                        callback=lambda s, a, u: self.select_row(u),
                        user_data=row["copy_id"],
                    )
                    dpg.bind_item_handler_registry(rid, "inventory-row-handlers")
                    for field in FIELDS[1:]:
                        v = row.get(field)
                        if field == "title":
                            v = combined_title(v, row.get("subtitle"))
                        elif field == "display_price_minor":
                            v = self.session.money(v)
                        from bookledger.ui.status_colors import (
                            INVENTORY_STATUS_COLORS,
                            status_color_for_theme,
                        )

                        color = cr.rgb(
                            status_color_for_theme(
                                INVENTORY_STATUS_COLORS[row["status"]],
                                self.session._active_theme,
                            )
                        )
                        dpg.add_text(str(v if v is not None else ""), color=color)
        dpg.configure_item("edit", enabled=self.selected is not None)

    def sort_inventory(self, sender, specs):
        if (
            self.page != "Inventory"
            or not specs
            or not dpg.does_item_exist(specs[0][0])
        ):
            return
        key = dpg.get_item_user_data(specs[0][0])
        reverse = specs[0][1] < 0
        if (key, reverse) == (self.inventory_key, self.inventory_reverse):
            return
        self.inventory_key = key
        self.inventory_reverse = reverse
        self._query()

    def select_row(self, cid):
        self.selected = cid
        dpg.configure_item("edit", enabled=True)

    def acquisitions(self):
        self.heading("Catalog intake", "body")
        dpg.add_text(
            "Add one physical copy at a time, with a dedicated photo and its own valuation.",
            parent="body",
            wrap=800,
        )
        dpg.add_button(
            label="+ Add a book", parent="body", callback=lambda: self.workflow("add")
        )
        dpg.add_text(
            "Tip: use Ctrl+N from anywhere in BookLedger to start intake.",
            parent="body",
        )
        dpg.add_separator(parent="body")
        self.heading("Intake rules", "body")
        for line in (
            "ISBN is optional; ISBN-10/13 check digits are validated with manual override.",
            "The seven required inputs must be valid before a copy can be saved.",
            "Metadata categories outside your approved genre list must be recategorized.",
            "Photos are compressed and stored in the portable BookLedger data folder.",
        ):
            dpg.add_text(line, parent="body", bullet=True, wrap=800)
        dpg.add_separator(parent="body")
        self.heading("Add Books Using Mobile App", "body")
        dpg.add_text(
            "Scan ISBN barcodes and capture book photos using the BookLedger Android companion.",
            parent="body",
            wrap=800,
        )

    def sales(self):
        rows = self.session.catalog.list_sales()
        self.heading(
            "Sale History - Revenue "
            + self.session.money(self.session.reports.sales_revenue()),
            "body",
        )
        if self.sale_key:
            rows = sorted(
                rows,
                key=lambda r: presentation._sales_sort_key(self.sale_key, r),
                reverse=self.sale_reverse,
            )
        else:
            rows = presentation._default_sales_order(rows)
        with dpg.table(
            parent="body",
            header_row=True,
            sortable=True,
            resizable=True,
            scrollY=True,
            height=-1,
            row_background=True,
            borders_innerH=True,
            callback=self.sort_sales,
            tag="sales-table",
        ):
            for key, label in zip(
                ("code", "title", "author", "sale_date", "sale_price"),
                ("Copy ID", "Title", "Author", "Date Sold", "Price"),
            ):
                dpg.add_table_column(
                    label=label,
                    user_data=key,
                    default_sort=key == self.sale_key,
                    prefer_sort_descending=key == self.sale_key and self.sale_reverse,
                )
            for row in rows:
                with dpg.table_row():
                    vals = (
                        row.get("copy_code", ""),
                        row.get("title", ""),
                        row.get("author", ""),
                        row.get("sale_date", ""),
                        self.session.money(
                            row.get("price_minor", row.get("sale_price_minor", 0))
                        )
                        + (" (Voided)" if row.get("voided_at") else ""),
                    )
                    for v in vals:
                        dpg.add_selectable(
                            label=str(v),
                            callback=lambda s, a, u: self.workflow("details", u),
                            user_data=row["copy_id"],
                        )
        dpg.set_value("count", f"{len(rows)} sale records")

    def sort_sales(self, sender, specs):
        if (
            self.page != "Sale History"
            or not specs
            or not dpg.does_item_exist(specs[0][0])
        ):
            return
        key = dpg.get_item_user_data(specs[0][0])
        reverse = specs[0][1] < 0
        if (key, reverse) == (self.sale_key, self.sale_reverse):
            return
        self.sale_key = key
        self.sale_reverse = reverse
        dpg.delete_item("body", children_only=True)
        self.sales()

    def reports(self):
        counts = self.session.catalog.counts()
        self.heading("Inventory Summary", "body")
        self.metric_row(
            "body",
            [
                (k, counts.get(k, 0))
                for k in ("Total copies", "Distinct Titles", *COPY_STATUSES)
            ],
        )
        self.heading("Inventory Valuation", "body")
        vals = self.session.reports.inventory_valuation()
        self.metric_row(
            "body",
            [
                (n, self.session.money(vals[k]))
                for n, k in (
                    ("Total Library Value", "total_library_value"),
                    ("Expected Revenue", "expected_revenue"),
                    ("Sales Revenue", "sales_revenue"),
                )
            ],
        )
        with dpg.group(horizontal=True, parent="body"):
            with dpg.child_window(width=175, height=350):
                for n in (
                    "Monthly Revenue",
                    "Genre",
                    "Format",
                    "Condition",
                    "Location",
                ):
                    dpg.add_button(
                        label=n,
                        width=-1,
                        callback=lambda s, a, u: self.report_select(u),
                        user_data=n,
                    )
            dpg.add_child_window(tag="chart", height=350, width=-1)
        self.report_select(self.report_view)
        dpg.set_value("count", "Ready")

    def report_select(self, name):
        self.report_view = name
        dpg.delete_item("chart", children_only=True)
        if name == "Monthly Revenue":
            with dpg.group(parent="chart", horizontal=True):
                dpg.add_button(label="Previous", callback=lambda: self.report_shift(-1))
                dpg.add_text(self.report_month.strftime("%B %Y"))
                dpg.add_button(label="Next", callback=lambda: self.report_shift(1))
            items = self.session.reports.monthly_revenue(
                self.report_month.year, self.report_month.month
            )
            xs = list(items)
            ys = [v / 100 for v in items.values()]
            labels = [str(x) for x in xs]
        else:
            k = name.lower()
            items = self.session.reports.copy_breakdown(k)
            labels = [str(r[k]) for r in items]
            xs = list(range(1, len(items) + 1))
            ys = [r["copy_count"] for r in items]
        if not xs:
            dpg.add_text("No data for this selection", parent="chart")
            return
        with dpg.plot(parent="chart", height=285, width=-1):
            x = dpg.add_plot_axis(
                dpg.mvXAxis, label="Day" if name == "Monthly Revenue" else "Copies"
            )
            y = dpg.add_plot_axis(
                dpg.mvYAxis,
                label=self.session.currency if name == "Monthly Revenue" else name,
                invert=name != "Monthly Revenue",
            )
            if name != "Monthly Revenue":
                dpg.set_axis_ticks(
                    y,
                    tuple(
                        (str(label), float(value)) for label, value in zip(labels, xs)
                    ),
                )
                dpg.add_bar_series(ys, xs, parent=y, horizontal=True)
            else:
                dpg.add_bar_series(xs, ys, parent=y)
            dpg.fit_axis_data(x)
            dpg.fit_axis_data(y)

    def report_shift(self, n):
        target = presentation._month_shift(self.report_month, n)
        earliest = self.session.reports.earliest_recorded_book_date()
        if target <= date.today().replace(day=1) and (
            not earliest or target >= earliest.replace(day=1)
        ):
            self.report_month = target
            self.report_select(self.report_view)

    def settings(self):
        self.settings_order = list(self.session.provider_settings.order)
        self.settings_enabled = dict(self.session.provider_settings.enabled)
        with dpg.tab_bar(parent="body", tag="settings-tabs"):
            for i, tab in enumerate(TABS):
                with dpg.tab(label=tab, tag="setting-tab-" + str(i)):
                    self.heading(tab, "setting-tab-" + str(i))
                    if i == 0:
                        dpg.add_text("Connection status: Not paired", color=cr.MUTED)
                        with dpg.table(
                            header_row=False, policy=dpg.mvTable_SizingStretchProp
                        ):
                            dpg.add_table_column()
                            dpg.add_table_column()
                            with dpg.table_row():
                                with dpg.group():
                                    dpg.add_text(
                                        "Desktop network addresses", color=cr.TEAL
                                    )
                                    dpg.add_text(
                                        "Mobile pairing and inbound capture are not yet migrated."
                                    )
                                    dpg.add_text("DNS-SD discovery: inactive")
                                    dpg.add_text("Mobile activity", color=cr.TEAL)
                                    records = (
                                        self.session.mobile_activity_store.latest()
                                    )
                                    for entry in records:
                                        dpg.add_text(
                                            str(entry.get("created_at", ""))
                                            + " "
                                            + str(entry.get("event", "")),
                                            wrap=400,
                                        )
                                    if not records:
                                        dpg.add_text("No mobile activity yet.")
                                with dpg.group():
                                    dpg.add_text(
                                        "Pair Android companion", color=cr.TEAL
                                    )
                                    dpg.add_text("Waiting for service.")
                                    dpg.add_button(
                                        label="Export APK",
                                        callback=lambda: self.settings_action(
                                            0, "export_apk"
                                        ),
                                    )
                                    dpg.add_button(
                                        label="Copy pairing code", enabled=False
                                    )
                                    dpg.add_button(
                                        label="New pairing code", enabled=False
                                    )
                                    dpg.add_button(label="Unpair device", enabled=False)
                        dpg.add_separator()
                        dpg.add_text("Connect your phone", color=cr.TEAL)
                        for text in (
                            "1. Export APK and install on Android.",
                            "2. Connect both devices to the same trusted local network.",
                            "3. Scan the desktop pairing QR code or enter the temporary code manually.",
                            "4. Confirm the connection and send a capture.",
                        ):
                            dpg.add_text(text, wrap=850)
                        dpg.add_text(
                            "Local HTTP requests are authenticated but unencrypted. Use a trusted network.",
                            wrap=850,
                        )
                    elif i == 1:
                        dpg.add_text(
                            "Enabled sources are searched from top to bottom. Use arrows to change priority.",
                            wrap=850,
                        )
                        dpg.add_group(tag="provider-list")
                        self.provider_rows()
                        with dpg.group(horizontal=True):
                            dpg.add_button(
                                label="Save Metadata Sources",
                                callback=self.provider_save,
                            )
                            dpg.add_button(
                                label="Restore Defaults",
                                callback=self.provider_defaults,
                            )
                            dpg.add_button(
                                label="ISBN Lookup Test",
                                callback=lambda: self.settings_action(
                                    1, "open_isbn_lookup_test"
                                ),
                            )
                        dpg.add_text("", tag="provider-result", wrap=800)
                    elif i == 2:
                        credentials = self.session._load_api_credentials()
                        for pid, name, description in (
                            ("google_books", "Google Books", "Optional API key"),
                            ("bigbook", "Bigbook", "API key required"),
                            ("hardcover", "Hardcover", "Personal API token required"),
                        ):
                            dpg.add_text(name + " - " + description, color=cr.TEAL)
                            with dpg.group(horizontal=True):
                                dpg.add_input_text(
                                    tag="api-" + pid,
                                    password=True,
                                    width=380,
                                    default_value=credentials.get(pid, ""),
                                )
                                dpg.add_button(
                                    label="Show / Hide",
                                    callback=lambda s, a, u: dpg.configure_item(
                                        "api-" + u,
                                        password=not dpg.get_item_configuration(
                                            "api-" + u
                                        )["password"],
                                    ),
                                    user_data=pid,
                                )
                                for action in ("Save", "Remove", "Test Lookup"):
                                    dpg.add_button(
                                        label=action,
                                        callback=lambda s, a, u: self.api_action(*u),
                                        user_data=(pid, action),
                                    )
                            dpg.add_text(
                                "Saved credentials are masked."
                                if credentials.get(pid)
                                else "No saved credential."
                            )
                    elif i == 3:
                        with dpg.table(
                            header_row=False, policy=dpg.mvTable_SizingStretchProp
                        ):
                            for _ in range(3):
                                dpg.add_table_column()
                            with dpg.table_row():
                                for header, items in (
                                    (
                                        "Backup and verification",
                                        (
                                            ("Back Up Now", "create_backup"),
                                            ("Restore Backup", "restore_backup"),
                                            ("Export to CSV", "export_inventory_csv"),
                                            ("Verify Database", "verify_database"),
                                        ),
                                    ),
                                    (
                                        "Copy and storage recovery",
                                        (
                                            ("Undo Delete", "restore_latest"),
                                            (
                                                "Retry Recovery",
                                                "retry_storage_recovery",
                                            ),
                                            ("Clear Trash", "clear_trash"),
                                            ("Purge Data", "purge_data"),
                                        ),
                                    ),
                                    (
                                        "Diagnostic log",
                                        (
                                            ("View Log", "view_log"),
                                            ("Clear Log", "clear_log"),
                                        ),
                                    ),
                                ):
                                    with dpg.group():
                                        dpg.add_text(header, color=cr.TEAL)
                                        for label, method in items:
                                            dpg.add_button(
                                                label=label,
                                                width=-1,
                                                callback=lambda s, a, u: (
                                                    self.settings_action(3, u)
                                                ),
                                                user_data=method,
                                            )
                                        if header == "Diagnostic log":
                                            dpg.add_checkbox(
                                                label="Enable Logging",
                                                default_value=self.session._logging_enabled,
                                                callback=self.logging_changed,
                                            )
                        dpg.add_text(
                            "Data operations are subject to existing service validation and confirmation.",
                            wrap=800,
                        )
                    elif i == 4:
                        dpg.add_group(tag="poster-preview")
                        self.poster_settings()
                    else:
                        self.preferences()
                    dpg.add_separator()
        dpg.set_value("count", "Ready")

    def provider_rows(self):
        from bookledger.provider_registry import PROVIDERS_BY_ID

        dpg.delete_item("provider-list", children_only=True)
        for pid in self.settings_order:
            with dpg.group(parent="provider-list", horizontal=True):
                dpg.add_checkbox(
                    default_value=self.settings_enabled.get(pid, False),
                    callback=lambda s, a, u: self.settings_enabled.__setitem__(u, a),
                    user_data=pid,
                )
                dpg.add_text(PROVIDERS_BY_ID[pid].name)
                dpg.add_button(
                    label="Up",
                    callback=lambda s, a, u: self.provider_move(u, -1),
                    user_data=pid,
                )
                dpg.add_button(
                    label="Down",
                    callback=lambda s, a, u: self.provider_move(u, 1),
                    user_data=pid,
                )

    def provider_move(self, pid, step):
        i = self.settings_order.index(pid)
        j = i + step
        if 0 <= j < len(self.settings_order):
            self.settings_order[i], self.settings_order[j] = (
                self.settings_order[j],
                self.settings_order[i],
            )
            self.provider_rows()

    def provider_defaults(self):
        from bookledger.provider_settings import ProviderSettings

        defaults = ProviderSettings.defaults()
        self.settings_order = list(defaults.order)
        self.settings_enabled = dict(defaults.enabled)
        self.provider_rows()

    def provider_save(self):
        from bookledger.services.metadata import MetadataLookupService
        from bookledger.provider_registry import build_providers
        from bookledger.provider_settings import ProviderSettings

        try:
            settings = ProviderSettings.defaults()
            settings.order = list(self.settings_order)
            settings.enabled = dict(self.settings_enabled)
            self.session.provider_settings_store.save(settings)
            self.session.provider_settings = settings
            self.session.metadata_lookup = MetadataLookupService(
                build_providers(
                    settings, credentials=self.session._load_api_credentials()
                )
            )
            dpg.set_value("provider-result", "Metadata sources saved.")
        except Exception as exc:
            dpg.set_value("provider-result", str(exc))

    def preferences(self):
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchProp):
            dpg.add_table_column()
            dpg.add_table_column()
            for kinds in (("genre", "format"), ("location", "Customize")):
                with dpg.table_row():
                    for kind in kinds:
                        with dpg.group():
                            dpg.add_text(kind.title(), color=cr.TEAL)
                            if kind != "Customize":
                                items = getattr(
                                    self.session.catalog,
                                    "list_"
                                    + (
                                        "locations"
                                        if kind == "location"
                                        else kind + "s"
                                    ),
                                )()
                                dpg.add_listbox(
                                    list(items),
                                    num_items=6,
                                    width=-1,
                                    tag="pref-" + kind,
                                )
                                with dpg.group(horizontal=True):
                                    for action in ("Add", "Rename", "Delete"):
                                        dpg.add_button(
                                            label=action,
                                            callback=lambda s, a, u: (
                                                self.preference_prompt(*u)
                                            ),
                                            user_data=(kind, action),
                                        )
                            else:
                                dpg.add_combo(
                                    ["Light", "Dark"],
                                    label="Appearance",
                                    default_value=self.appearance,
                                    callback=self.theme_changed,
                                )
                                from bookledger.ui.desktop_presentation import ACCENTS

                                dpg.add_combo(
                                    list(ACCENTS),
                                    label="Accent color",
                                    default_value=self.session._accent_name,
                                    callback=self.accent_changed,
                                )
                                with dpg.group(horizontal=True):
                                    for name, method in (
                                        ("Change Logo", "_change_shop_logo"),
                                        ("Clear Logo", "_clear_shop_logo"),
                                    ):
                                        dpg.add_button(
                                            label=name,
                                            callback=lambda s, a, u: (
                                                self.settings_action(5, u)
                                            ),
                                            user_data=method,
                                        )
                                dpg.add_input_text(
                                    label="Logo link",
                                    tag="logo-link",
                                    default_value=str(
                                        self.session.config_store.get(
                                            ("preferences", "shop_url"), ""
                                        )
                                        or ""
                                    ),
                                )
                                with dpg.group(horizontal=True):
                                    dpg.add_button(
                                        label="Add Logo Link",
                                        callback=self.save_logo_link,
                                    )
                                    dpg.add_button(
                                        label="Clear Logo Link",
                                        callback=lambda: self.settings_action(
                                            5, "_clear_shop_url"
                                        ),
                                    )
                                dpg.add_text("Currency: " + self.session.currency)

    def preference_prompt(self, kind, action):
        current = dpg.get_value("pref-" + kind)
        if action != "Add" and not current:
            return
        if dpg.does_item_exist("pref-dialog"):
            dpg.delete_item("pref-dialog")
        with dpg.window(
            tag="pref-dialog",
            label=action + " " + kind,
            modal=True,
            width=450,
            height=170,
            no_close=True,
        ):
            dpg.add_text(
                "Delete " + current + "?"
                if action == "Delete"
                else "Enter " + kind + " name"
            )
            if action != "Delete":
                dpg.add_input_text(
                    tag="pref-value",
                    default_value=current if action == "Rename" else "",
                    width=-1,
                )
            dpg.add_text("", tag="pref-error", color=(255, 100, 100, 255), wrap=420)
            dpg.add_button(
                label="Confirm",
                callback=lambda: self.preference_commit(kind, action, current),
            )
            dpg.add_button(
                label="Cancel", callback=lambda: dpg.delete_item("pref-dialog")
            )

    def preference_commit(self, kind, action, current):
        catalog = self.session.catalog
        try:
            if action == "Add":
                getattr(catalog, "add_" + kind)(dpg.get_value("pref-value"))
            elif action == "Rename":
                getattr(catalog, "rename_" + kind)(current, dpg.get_value("pref-value"))
            else:
                getattr(catalog, "delete_" + kind)(current)
            dpg.delete_item("pref-dialog")
            self.show("Settings")
            dpg.set_value("settings-tabs", "setting-tab-5")
        except Exception as exc:
            dpg.set_value("pref-error", str(exc))

    def reset_colors(self):
        from bookledger.ui.desktop_presentation import ACCENTS

        cr.PAGE, cr.SURFACE, cr.BORDER, cr.PREVIEW_BG, cr.TEXT, cr.MUTED = map(
            cr.rgb,
            ("#18212c", "#213142", "#395064", "#152432", "#edf3fa", "#bfd0df")
            if self.appearance == "Dark"
            else ("#f3f6fa", "#ffffff", "#cedce6", "#edf3f7", "#243447", "#465d73"),
        )
        cr.TEAL = cr.rgb(ACCENTS[self.session._accent_name][0])
        self._theme()
        self.show(self.page)
        if self.page == "Settings":
            dpg.set_value("settings-tabs", "setting-tab-5")

    def poster_settings(self):
        from bookledger.services.posters import POSTER_FIELDS
        from copy import deepcopy

        self.template_rows = self.session.posters.list_templates()
        selected = self.session.config_store.get(("preferences", "poster_template_id"))
        row = next(
            (r for r in self.template_rows if r["id"] == selected),
            self.template_rows[0] if self.template_rows else None,
        )
        self.poster_ref = row["background_ref"] if row else ""
        self.poster_elements = deepcopy(row["elements"]) if row else []
        self.poster_selected = None
        self.poster_drag = None
        self.poster_scope = (0, 0, 600, 550)
        self.poster_scene_texture = None
        with dpg.group(parent="poster-preview", horizontal=True):
            dpg.add_button(label="Upload Background", callback=self.poster_upload)
            dpg.add_button(label="Save as New Template", callback=self.poster_save)
            dpg.add_button(label="Discard Template", callback=self.poster_discard)
            dpg.add_button(
                label="Open Poster Folder", callback=self.session._open_poster_folder
            )
        dpg.add_combo(
            [r["name"] for r in self.template_rows],
            label="Select Template",
            parent="poster-preview",
            tag="poster-select",
            default_value=row["name"] if row else "",
            callback=self.poster_select,
        )
        with dpg.group(parent="poster-preview", horizontal=True):
            with dpg.child_window(width=175, height=500):
                dpg.add_text("Add field")
                for field in POSTER_FIELDS:
                    dpg.add_button(
                        label=field,
                        width=-1,
                        callback=lambda s, a, u: self.poster_add(u),
                        user_data=field,
                    )
            with dpg.child_window(width=525, height=505):
                dpg.add_drawlist(510, 480, tag="poster-canvas")
            with dpg.child_window(width=-1, height=500):
                dpg.add_text("Selected element")
                dpg.add_input_int(
                    label="Font size",
                    default_value=28,
                    min_value=8,
                    max_value=160,
                    min_clamped=True,
                    max_clamped=True,
                    width=80,
                    tag="poster-font",
                    callback=self.poster_font,
                )
                dpg.add_button(label="Remove element", callback=self.poster_remove)
                dpg.add_text(
                    "Drag to move. Drag the lower-right handle to resize.", wrap=200
                )
        dpg.add_text(
            "Choose a background to begin." if not row else "Template loaded.",
            parent="poster-preview",
            tag="poster-message",
            wrap=800,
        )
        self.poster_draw()

    def poster_draw(self):
        if not dpg.does_item_exist("poster-canvas"):
            return
        dpg.delete_item("poster-canvas", children_only=True)
        if self.poster_scene_texture is not None and dpg.does_item_exist(
            self.poster_scene_texture
        ):
            dpg.delete_item(self.poster_scene_texture)
            self.poster_scene_texture = None
        width, height = 510, 480
        x0, y0 = 10, 10
        w, h = 490, 460
        if self.poster_ref:
            try:
                with Image.open(
                    self.session.posters.resolve_background(self.poster_ref)
                ) as img:
                    image = img.convert("RGBA")
                    image.thumbnail((490, 460))
                w, h = image.size
                x0 = (width - w) // 2
                y0 = (height - h) // 2
                self.poster_scene_texture = dpg.add_static_texture(
                    w,
                    h,
                    array("f", [v / 255 for v in image.tobytes()]),
                    parent="textures",
                )
                dpg.draw_image(
                    self.poster_scene_texture,
                    (x0, y0),
                    (x0 + w, y0 + h),
                    parent="poster-canvas",
                )
            except (OSError, ValueError) as exc:
                dpg.set_value("poster-message", str(exc))
        else:
            dpg.draw_rectangle(
                (x0, y0),
                (x0 + w, y0 + h),
                fill=(255, 255, 255, 255),
                color=(150, 160, 175, 255),
                parent="poster-canvas",
            )
            dpg.draw_text(
                (190, 218),
                "Poster canvas",
                color=(120, 130, 142, 255),
                size=20,
                parent="poster-canvas",
            )
        self.poster_scope = (x0, y0, w, h)
        self.poster_draw_elements()

    def poster_draw_elements(self):
        if dpg.does_item_exist("poster-elements"):
            dpg.delete_item("poster-elements")
        node = dpg.add_draw_node(parent="poster-canvas", tag="poster-elements")
        x0, y0, w, h = self.poster_scope
        for i, e in enumerate(self.poster_elements):
            x = x0 + e["x"] * w
            y = y0 + e["y"] * h
            ex = x + e["w"] * w
            ey = y + e["h"] * h
            active = i == self.poster_selected
            color = (15, 125, 100, 255) if active else (20, 30, 45, 255)
            dpg.draw_rectangle(
                (x, y),
                (ex, ey),
                color=color if active or e["field"] == "Photo" else (0, 0, 0, 0),
                parent=node,
                thickness=2 if active else 1,
            )
            dpg.draw_text(
                (x + 2, y + 2),
                e["field"],
                color=color,
                size=max(8, int(e.get("font_size", 28) * w / 600)),
                parent=node,
            )
            if active:
                dpg.draw_rectangle(
                    (ex - 6, ey - 6),
                    (ex + 3, ey + 3),
                    fill=color,
                    color=color,
                    parent=node,
                )

    def poster_add(self, field):
        if not self.poster_ref:
            dpg.set_value("poster-message", "Upload a background first.")
            return
        photo = field == "Photo"
        self.poster_elements.append(
            {
                "field": field,
                "type": "image" if photo else "text",
                "x": 0.08,
                "y": 0.08 + (len(self.poster_elements) % 8) * 0.085,
                "w": 0.34 if photo else 0.48,
                "h": 0.28 if photo else 0.10,
                "font_size": 28,
                "font_family": "Arial",
            }
        )
        self.poster_selected = len(self.poster_elements) - 1
        dpg.set_value("poster-font", 28)
        self.poster_draw_elements()

    def poster_font(self, sender, value):
        if self.poster_selected is not None:
            self.poster_elements[self.poster_selected]["font_size"] = max(
                8, min(160, int(value))
            )
            self.poster_draw_elements()

    def poster_remove(self):
        if self.poster_selected is not None:
            self.poster_elements.pop(self.poster_selected)
            self.poster_selected = None
            self.poster_draw_elements()

    def poster_select(self, sender, value):
        row = next((r for r in self.template_rows if r["name"] == value), None)
        if row:
            self.poster_ref = row["background_ref"]
            self.poster_elements = [dict(x) for x in row["elements"]]
            self.poster_selected = None
            self.session.config_store.set(
                ("preferences", "poster_template_id"), row["id"]
            )
            self.poster_draw()
            dpg.set_value("poster-message", "Loaded " + row["name"])

    def poster_save(self):
        try:
            row = self.session.posters.save_template(
                self.poster_ref, self.poster_elements
            )
            self.session.config_store.set(
                ("preferences", "poster_template_id"), row["id"]
            )
            self.template_rows = self.session.posters.list_templates()
            dpg.configure_item(
                "poster-select", items=[r["name"] for r in self.template_rows]
            )
            dpg.set_value("poster-select", row["name"])
            dpg.set_value("poster-message", "Saved " + row["name"])
        except Exception as exc:
            dpg.set_value("poster-message", str(exc))

    def poster_point(self):
        x, y = dpg.get_drawing_mouse_pos()
        ox, oy, w, h = self.poster_scope
        return (x - ox) / w, (y - oy) / h

    def poster_down(self, *_):
        if (
            self.page != "Settings"
            or not dpg.does_item_exist("poster-canvas")
            or not dpg.is_item_hovered("poster-canvas")
        ):
            return
        x, y = self.poster_point()
        self.poster_selected = None
        self.poster_drag = None
        for i in range(len(self.poster_elements) - 1, -1, -1):
            e = self.poster_elements[i]
            ex = e["x"] + e["w"]
            ey = e["y"] + e["h"]
            if e["x"] - 0.02 <= x <= ex + 0.02 and e["y"] - 0.02 <= y <= ey + 0.02:
                self.poster_selected = i
                self.poster_drag = (
                    x,
                    y,
                    e.copy(),
                    abs(x - ex) < 0.025 and abs(y - ey) < 0.025,
                )
                dpg.set_value("poster-font", e["font_size"])
                break
        self.poster_draw_elements()

    def poster_move(self, *_):
        if getattr(self, "poster_drag", None) is None or self.poster_selected is None:
            return
        x, y = self.poster_point()
        sx, sy, old, resize = self.poster_drag
        e = self.poster_elements[self.poster_selected]
        if resize:
            e["w"] = min(1 - e["x"], max(0.025, old["w"] + x - sx))
            e["h"] = min(1 - e["y"], max(0.025, old["h"] + y - sy))
        else:
            e["x"] = min(1 - e["w"], max(0, old["x"] + x - sx))
            e["y"] = min(1 - e["h"], max(0, old["y"] + y - sy))
        self.poster_draw_elements()

    def poster_up(self, *_):
        self.poster_drag = None

    def about(self):
        self.heading("BookLedger", "body")
        dpg.add_text(
            "Version "
            + __version__
            + " | Personal book collection and inventory manager",
            parent="body",
        )
        dpg.add_button(
            label="Project on GitHub",
            parent="body",
            callback=lambda: self.session._open_github(),
        )
        name, title, blocks = ABOUT_GUIDE_PAGES[self.about_index]
        self.heading(title, "body")
        for kind, label, value in blocks:
            if label:
                dpg.add_text(label, parent="body", color=cr.TEAL)
            if isinstance(value, str):
                dpg.add_text(value, parent="body", wrap=800)
            else:
                for a, b in value:
                    dpg.add_text(a + " " + b, parent="body", wrap=800)
        with dpg.group(parent="body", horizontal=True):
            dpg.add_button(
                label="Previous",
                callback=lambda: self.about_shift(-1),
                enabled=self.about_index > 0,
            )
            dpg.add_text(f"{self.about_index + 1}/{len(ABOUT_GUIDE_PAGES)}")
            dpg.add_button(
                label="Next",
                callback=lambda: self.about_shift(1),
                enabled=self.about_index < len(ABOUT_GUIDE_PAGES) - 1,
            )

    def about_shift(self, n):
        self.about_index = max(0, min(len(ABOUT_GUIDE_PAGES) - 1, self.about_index + n))
        dpg.delete_item("body", children_only=True)
        self.about()

    def update_page(self):
        self.heading("BookLedger Update", "body")
        dpg.add_text(
            "Installed: " + __version__ + "   Available: not checked",
            parent="body",
            tag="update-versions",
        )
        dpg.add_text(
            "Check the official BookLedger GitHub releases when ready.",
            parent="body",
            tag="update-message",
            wrap=850,
        )
        self.heading("Release notes", "body")
        dpg.add_input_text(
            parent="body",
            tag="update-notes",
            multiline=True,
            readonly=True,
            width=-1,
            height=300,
        )
        dpg.add_text("", tag="update-status", parent="body")
        with dpg.group(parent="body", horizontal=True):
            dpg.add_button(
                label="Check Again", callback=self.update_check, tag="update-check"
            )
            for label, action in (
                ("Open Release Page", "_open_release"),
                ("Download & Verify", "_download"),
                ("Cancel Download", "_cancel_download"),
                ("Open Download Folder", "_open_download_folder"),
            ):
                dpg.add_button(
                    label=label,
                    callback=lambda s, a, u: getattr(self.update_controller, u)(),
                    user_data=action,
                    tag="update" + action,
                    enabled=False,
                )

    def card_at_pointer(self):
        if self.page not in ("Catalog", "Dashboard") or any(
            dpg.does_item_exist(t)
            for t in ("edit-form", "details-dialog", "copy-context")
        ):
            return None
        mx, my = dpg.get_mouse_pos(local=False)
        gx, gy = dpg.get_item_pos("grid")
        gw, gh = dpg.get_item_rect_size("grid")
        if not (gx <= mx < gx + gw - 12 and gy <= my < gy + gh):
            return None
        x, y = mx - gx, my - gy + dpg.get_y_scroll("grid")
        for cid, c in self.cards.items():
            cx, cy = c.position
            if cx <= x < cx + cr.CARD_WIDTH and cy <= y < cy + cr.CARD_HEIGHT:
                return cid
        return None

    def double_click(self, *_):
        if self.page == "Inventory":
            return
        cid = self.card_at_pointer()
        if cid is not None:
            self.workflow("details", cid)

    def right_click(self, *_):
        if self.page == "Inventory":
            return
        cid = self.card_at_pointer()
        if cid is None:
            return
        self.copy_context(cid)

    def inventory_context(self, sender, data):
        item = data[1] if isinstance(data, (tuple, list)) else data
        if self.page == "Inventory" and dpg.does_item_exist(item):
            self.selected = dpg.get_item_user_data(item)
            self.copy_context(self.selected)

    def inventory_double(self, sender, data):
        item = data[1] if isinstance(data, (tuple, list)) else data
        if self.page == "Inventory" and dpg.does_item_exist(item):
            self.workflow("edit", dpg.get_item_user_data(item))

    def copy_context(self, cid):
        self.close_context()
        row = self.session.catalog.get_copy(cid)
        if not row:
            return
        x, y = dpg.get_mouse_pos(local=False)
        with dpg.window(
            tag="copy-context",
            label=row["copy_code"],
            pos=(int(x), int(y)),
            width=215,
            autosize=True,
            no_resize=True,
            no_collapse=True,
        ):
            for label, action, enabled in (
                ("View Details", "details", True),
                ("Create Poster", "poster", row["status"] != "Sold"),
                *[
                    (
                        f"Mark as {s}" + (" (Current)" if row["status"] == s else ""),
                        s,
                        row["status"] != s,
                    )
                    for s in COPY_STATUSES
                ],
                ("Edit Book", "edit", True),
                ("Delete Book", "delete", True),
            ):
                dpg.add_button(
                    label=label,
                    width=-1,
                    enabled=enabled,
                    callback=lambda s, a, u: self.workflow(*u),
                    user_data=(action, cid),
                )

    def close_context(self):
        if dpg.does_item_exist("copy-context"):
            dpg.delete_item("copy-context")

    def details(self, cid):
        row = self.session.catalog.get_copy_details(cid)
        if row is None:
            return
        if dpg.does_item_exist("details-dialog"):
            dpg.delete_item("details-dialog")
        self.details_texture = None
        w, h = client_size(self.hwnd)
        with dpg.window(
            tag="details-dialog",
            label="View Details - " + row["copy_code"],
            modal=True,
            width=650,
            height=650,
            pos=(max(0, (w - 650) // 2), max(0, (h - 650) // 2)),
            no_close=True,
        ):
            with dpg.group(horizontal=True):
                with dpg.child_window(width=176, height=570):
                    try:
                        from PIL import ImageOps

                        with Image.open(
                            self.session.paths.data / row["photo_path"]
                        ) as src:
                            im = ImageOps.contain(src.convert("RGBA"), (156, 234))
                        self.details_texture = dpg.add_static_texture(
                            im.width,
                            im.height,
                            array("f", [v / 255 for v in im.tobytes()]),
                            parent="textures",
                        )
                        dpg.add_image(self.details_texture)
                    except OSError:
                        dpg.add_text("Photo unavailable")
                    dpg.add_text(row["copy_code"])
                    dpg.add_text(row["status"], color=cr.TEAL)
                with dpg.child_window(width=-1, height=570):
                    for key, label in (
                        ("title", "Title"),
                        ("subtitle", "Subtitle"),
                        ("author", "Author"),
                        ("isbn", "ISBN"),
                        ("genre", "Genre"),
                        ("publisher", "Publisher"),
                        ("publication_year", "Publication Year"),
                        ("edition", "Edition"),
                        ("page_count", "Page Count"),
                        ("metadata_source", "Metadata"),
                        ("srp_minor", "SRP (reference)"),
                        ("copy_number", "Physical Copy"),
                        ("copy_id", "Internal Copy ID"),
                        ("copy_code", "Copy Code"),
                        ("format", "Format"),
                        ("condition", "Condition"),
                        ("location", "Location"),
                        ("status", "Status"),
                        ("display_price_minor", "Price"),
                        ("book_details", "Book Details"),
                    ):
                        value = row.get(key)
                        if key == "subtitle" and not value:
                            continue
                        if (
                            key in ("srp_minor", "display_price_minor")
                            and value is not None
                        ):
                            value = self.session.money(value)
                        dpg.add_text(label, color=cr.TEAL)
                        dpg.add_text(
                            str(value if value is not None else "No Data"), wrap=415
                        )
                    dpg.add_separator()
                    dpg.add_text("Sale history", color=cr.TEAL)
                    dpg.add_text(
                        self.session._sale_history_text(row.get("sale_history", [])),
                        wrap=415,
                    )
            dpg.add_button(label="Close", callback=self.details_close)

    def details_close(self):
        if dpg.does_item_exist("details-dialog"):
            dpg.delete_item("details-dialog")
        tex = getattr(self, "details_texture", None)
        if tex and dpg.does_item_exist(tex):
            dpg.delete_item(tex)
        self.details_texture = None
