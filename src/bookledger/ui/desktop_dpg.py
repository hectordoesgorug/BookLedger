"""Dear PyGui desktop workspace. Existing library services remain authoritative."""

from datetime import date
from array import array
from functools import partial

import dearpygui.dearpygui as dpg
from PIL import Image, ImageDraw, ImageFont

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
from bookledger.ui.desktop_mobile import DesktopMobile
from bookledger.ui.desktop_settings import DesktopSettings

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


class DesktopApp(DesktopSettings, DesktopMobile, DesktopWorkflows, cr.Catalog):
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
        cr.TEAL = cr.rgb(ACCENTS[self.session._accent_name][0])
        self._theme()
        with dpg.font_registry():
            self.metric_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 36)
            self.button_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 17)
            self.label_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 19)
            self.section_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 20)
            self.detail_title_font = dpg.add_font("C:/Windows/Fonts/segoeuib.ttf", 24)
        with dpg.texture_registry():
            im = Image.open(resource_path("assets", "banner.png")).convert("RGBA")
            im.thumbnail((186, 62))
            values = array("f", [x / 255 for x in im.tobytes()])
            self.banner_size = im.size
            self.banner = dpg.add_static_texture(im.width, im.height, values)
            icon = Image.open(resource_path("assets", "icon.ico")).convert("RGBA")
            icon.thumbnail((44, 44))
            self.brand_icon = dpg.add_static_texture(
                icon.width, icon.height, array("f", [v / 255 for v in icon.tobytes()])
            )
            self.icons = {}
            for name, file, _ in NAVIGATION_ITEMS:
                mask = render_svg_icon(
                    resource_path("assets", file), frame_size=28, content_size=24
                )
                if mask is not None:
                    mask = mask.convert("RGBA")
                    icon = Image.new("RGBA", mask.size, "white")
                    icon.putalpha(mask.getchannel("A"))
                    pad = Image.new("RGBA", (40, 28), (0, 0, 0, 0))
                    pad.alpha_composite(icon, ((40 - icon.width) // 2, 0))
                    icon = pad
                    self.icons[name] = dpg.add_static_texture(
                        icon.width,
                        icon.height,
                        array("f", [v / 255 for v in icon.tobytes()]),
                    )
        self.setup_icons = []
        with dpg.texture_registry():
            for name in ("phone", "wifi", "qr", "link", "check"):
                mask = render_svg_icon(
                    resource_path("assets", "setup-" + name + ".svg"),
                    frame_size=24,
                    content_size=20,
                )
                icon = Image.new("RGBA", mask.size, "white")
                icon.putalpha(mask.convert("RGBA").getchannel("A"))
                self.setup_icons.append(
                    dpg.add_static_texture(
                        icon.width,
                        icon.height,
                        array("f", [v / 255 for v in icon.tobytes()]),
                    )
                )
        self.nav_textures = {}
        with dpg.texture_registry():
            for name, file, _ in NAVIGATION_ITEMS:
                for collapsed in (False, True):
                    for state in ("normal", "hover", "active"):
                        width = 44 if collapsed else 186
                        img = Image.new("RGBA", (width, 43), (0, 0, 0, 0))
                        mask = render_svg_icon(
                            resource_path("assets", file),
                            frame_size=30,
                            content_size=28 if state != "normal" else 24,
                        )
                        if mask is not None:
                            icon = Image.new("RGBA", mask.size, "white")
                            icon.putalpha(mask.convert("RGBA").getchannel("A"))
                            img.alpha_composite(
                                icon, ((width - 30) // 2 if collapsed else 10, 6)
                            )
                        if not collapsed:
                            font = ImageFont.truetype(
                                "C:/Windows/Fonts/segoeuib.ttf"
                                if state == "active"
                                else "C:/Windows/Fonts/segoeui.ttf",
                                14 if state == "active" else 13,
                            )
                            draw = ImageDraw.Draw(img)
                            bb = draw.textbbox((0, 0), name, font=font)
                            draw.text(
                                (50, (43 - (bb[3] - bb[1])) / 2 - bb[1]),
                                name,
                                font=font,
                                fill="white",
                            )
                        self.nav_textures[(name, collapsed, state)] = (
                            dpg.add_static_texture(
                                width, 43, array("f", [v / 255 for v in img.tobytes()])
                            )
                        )
        self.nav_state = {}
        self.action_buttons = {}
        self.card_title_color = self.accent_text()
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
            self.blank,
            parent="sidebar",
            tag="shop-logo",
            width=1,
            height=1,
            callback=self.open_shop_link,
            show=False,
        )
        self.shop_texture = None
        dpg.add_image_button(
            self.banner,
            parent="sidebar",
            tag="brand",
            width=self.banner_size[0],
            height=self.banner_size[1],
            pos=(10, 10),
            callback=lambda: self.session._open_github(),
        )
        with dpg.theme() as brand_theme:
            with dpg.theme_component(dpg.mvImageButton):
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 0, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_color(dpg.mvThemeCol_Button, (0, 0, 0, 0))
        dpg.bind_item_theme("brand", brand_theme)
        for i, p in enumerate(PAGES):
            # One full-row button and one texture; no independently hovered icon.
            dpg.add_image_button(
                self.nav_textures[(p, False, "normal")],
                tag="nav-" + p,
                parent="sidebar",
                width=186,
                height=43,
                pos=(12, 85 + i * 50),
                callback=lambda s, a, u: self.show(u),
                user_data=p,
            )
        with dpg.theme() as self.nav_normal:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_Button, cr.SIDEBAR)
                dpg.add_theme_color(
                    dpg.mvThemeCol_ButtonHovered, cr.TEAL, tag="nav-hover-color"
                )
                dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 0, 0)
        with dpg.theme() as self.nav_active:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(
                    dpg.mvThemeCol_Button, cr.TEAL, tag="nav-active-color"
                )
                dpg.add_theme_color(
                    dpg.mvThemeCol_ButtonHovered, cr.TEAL, tag="nav-active-hover-color"
                )
                dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 0, 0)
        with dpg.theme() as self.primary_theme:
            with dpg.theme_component(dpg.mvButton):
                dpg.add_theme_color(dpg.mvThemeCol_Button, cr.TEAL, tag="primary-bg")
                dpg.add_theme_color(
                    dpg.mvThemeCol_ButtonHovered, cr.TEAL, tag="primary-hover"
                )
                dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 8)
        with dpg.theme() as self.accent_outline:
            with dpg.theme_component(dpg.mvButton):
                dpg.add_theme_color(dpg.mvThemeCol_Button, cr.SURFACE, tag="outline-bg")
                dpg.add_theme_color(
                    dpg.mvThemeCol_Border, self.accent_text(), tag="outline-border"
                )
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1)
        for attr, primary, outline in (
            ("primary_image_theme", True, False),
            ("outline_image_theme", False, True),
            ("image_button_theme", False, False),
        ):
            with dpg.theme() as theme:
                with dpg.theme_component(dpg.mvImageButton):
                    dpg.add_theme_color(
                        dpg.mvThemeCol_Button,
                        (0, 0, 0, 0),
                        tag=attr + "-bg",
                    )
                    dpg.add_theme_color(
                        dpg.mvThemeCol_Border,
                        (0, 0, 0, 0),
                        tag=attr + "-border",
                    )
                    dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 0, 0)
                    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 8)
                    dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                    for state in ("ButtonHovered", "ButtonActive"):
                        dpg.add_theme_color(
                            getattr(dpg, "mvThemeCol_" + state), (0, 0, 0, 0)
                        )
            setattr(self, attr, theme)
        with dpg.theme() as self.danger_theme:
            with dpg.theme_component(dpg.mvButton):
                dpg.add_theme_color(
                    dpg.mvThemeCol_Text,
                    cr.rgb("#ffa8a1" if self.appearance == "Dark" else "#a72820"),
                    tag="danger-text",
                )
        with dpg.theme() as self.table_theme:
            with dpg.theme_component(dpg.mvTable):
                dpg.add_theme_style(dpg.mvStyleVar_CellPadding, 9, 6)
        with dpg.theme() as self.select_theme:
            with dpg.theme_component(dpg.mvSelectable):
                dpg.add_theme_color(dpg.mvThemeCol_Header, (0, 0, 0, 0))
                dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, (0, 0, 0, 0))
                dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, (0, 0, 0, 0))
        with dpg.theme() as self.form_window_theme:
            with dpg.theme_component(dpg.mvWindowAppItem):
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 10, 8)
        with dpg.theme() as self.metric_theme:
            with dpg.theme_component(dpg.mvChildWindow):
                dpg.add_theme_color(dpg.mvThemeCol_ChildBg, cr.SURFACE, tag="metric-bg")
                dpg.add_theme_color(
                    dpg.mvThemeCol_Border, cr.BORDER, tag="metric-border"
                )
                dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 7)
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 10, 6)
                dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 1)
        dpg.add_child_window(
            parent="main",
            tag="filter-panel",
            width=1000,
            height=66,
            pos=(228, 117),
            border=True,
            no_scrollbar=True,
        )
        dpg.bind_item_theme("filter-panel", self.metric_theme)
        for tag in (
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
        ):
            dpg.move_item(tag, parent="filter-panel")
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
        dpg.bind_item_theme("add", self.primary_theme)
        dpg.bind_item_font("add", self.button_font)
        dpg.configure_item("add", height=32)
        search_image = Image.new("RGBA", (22, 24), (0, 0, 0, 0))
        draw = ImageDraw.Draw(search_image)
        draw.ellipse((4, 4, 14, 14), outline="white", width=2)
        draw.line((5, 13, 1, 18), fill="white", width=2)
        texture = dpg.add_static_texture(
            22,
            24,
            array("f", [v / 255 for v in search_image.tobytes()]),
            parent="textures",
        )
        dpg.add_image(
            texture,
            tag="search-icon",
            parent="main",
            pos=(986, 22),
            width=22,
            height=24,
            tint_color=cr.TEXT,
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
        with dpg.item_handler_registry(tag="sales-row-handlers"):
            dpg.add_item_double_clicked_handler(
                button=dpg.mvMouseButton_Left, callback=self.sales_double
            )
        with dpg.handler_registry():
            dpg.add_mouse_click_handler(
                button=dpg.mvMouseButton_Left, callback=self.context_outside
            )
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
                key=dpg.mvKey_F5,
                callback=lambda: (
                    self.show(self.page) if not self._modal_open() else None
                ),
            )
            dpg.add_key_press_handler(
                key=dpg.mvKey_N, callback=lambda: self.shortcut("n")
            )
            dpg.add_key_press_handler(
                key=dpg.mvKey_F, callback=lambda: self.shortcut("f")
            )
        self.layout_size = None
        self.refresh_shop_logo()
        self.show("Dashboard")

    def refresh_shop_logo(self):
        from bookledger.resources import resolve_managed_logo

        previous = self.shop_texture
        dpg.configure_item("shop-logo", texture_tag=self.blank, show=False)
        self.shop_texture = None
        if previous and dpg.does_item_exist(previous):
            dpg.delete_item(previous)
        path = resolve_managed_logo(
            self.session.paths.data,
            self.session.config_store.get(("preferences", "shop_logo_path"), ""),
        )
        if path:
            with Image.open(path) as source:
                image = source.convert("RGBA")
                image.thumbnail((180, 85))
            self.shop_texture = dpg.add_static_texture(
                image.width,
                image.height,
                array("f", (v / 255 for v in image.tobytes())),
                parent="textures",
            )
            dpg.configure_item(
                "shop-logo",
                texture_tag=self.shop_texture,
                width=image.width,
                height=image.height,
                show=not self.collapsed,
            )
        self.layout_size = None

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
        dpg.configure_item(
            "brand",
            texture_tag=self.brand_icon if self.collapsed else self.banner,
            pos=(12, 18) if self.collapsed else (10, 10),
            width=44 if self.collapsed else self.banner_size[0],
            height=44 if self.collapsed else self.banner_size[1],
            show=True,
        )
        dpg.configure_item(
            "shop-logo",
            show=not self.collapsed and self.shop_texture is not None,
            pos=(12, max(545, h - 126)),
        )
        self.refresh_navigation()
        dpg.configure_item(
            "collapse", pos=(x, 23), label=">>" if self.collapsed else "<<"
        )
        dpg.configure_item("heading", pos=(x + 47, 14))
        dpg.configure_item("catalog-subtitle", pos=(x + 2, 83), color=cr.TEXT)
        dpg.configure_item("search", pos=(w - 270, 23), width=248)
        dpg.configure_item("search-icon", pos=(w - 294, 22))
        for tag, off in (("add", 145), ("refresh", 255), ("edit", 280)):
            dpg.configure_item(tag, pos=(w - off, 76))
        dpg.configure_item("filter-panel", pos=(x, 117), width=bw, height=66)
        avail = max(260, bw - (230 if self.page == "Catalog" else 85))
        off = 10
        for k, f in zip(
            ("genre", "condition", "location", "status"), (0.28, 0.23, 0.24, 0.25)
        ):
            width = int(avail * f)
            dpg.configure_item(k + "-label", pos=(off, 8))
            dpg.configure_item(k, pos=(off, 28), width=max(55, width - 6))
            off += width
        dpg.configure_item("clear", pos=(off, 28), width=50)
        dpg.configure_item("sort-label", pos=(off + 57, 8))
        dpg.configure_item("sort", pos=(off + 57, 28), width=max(60, bw - off - 125))
        dpg.configure_item("direction", pos=(bw - 52, 28), width=42)
        dpg.configure_item("count", pos=(x, h - 27))
        dpg.configure_item(
            "version-label",
            pos=(w - int(dpg.get_text_size("Version " + __version__)[0]) - 18, h - 25),
        )
        dpg.configure_item(
            "body",
            pos=(x, 185 if self.page == "Inventory" else 75),
            width=bw,
            height=max(100, h - (218 if self.page == "Inventory" else 108)),
        )
        dpg.configure_item("dash-top", pos=(x, 75), width=bw, height=205)
        dpg.configure_item("dash-bottom", pos=(x, h - 150), width=bw, height=122)
        dpg.configure_item(
            "grid",
            pos=(x, 280 if self.page == "Dashboard" else 185),
            width=bw,
            height=max(100, h - (438 if self.page == "Dashboard" else 218)),
        )
        self.layout_dirty = True
        if self.page == "Settings" and dpg.does_item_exist("pref-panel-genre"):
            height = max(350, (h - 154) // 2)
            for kind in ("genre", "format", "location", "Customize"):
                dpg.configure_item("pref-panel-" + kind, height=height)
                if kind != "Customize":
                    dpg.configure_item("pref-list-" + kind, height=height - 86)
        if self.page == "Reports" and dpg.does_item_exist("chart"):
            self.report_select(self.report_view)
        if dpg.does_item_exist("poster-canvas"):
            middle = max(310, bw - 380)
            height = max(360, h - 300)
            new = (middle - 18, height - 16)
            if new != self.poster_canvas_size:
                self.poster_canvas_size = new
                for tag in ("poster-left", "poster-middle", "poster-right"):
                    dpg.configure_item(tag, height=height)
                dpg.configure_item("poster-middle", width=middle)
                dpg.configure_item("poster-canvas", width=new[0], height=new[1])
                self.poster_draw()

    def show(self, page):
        self.close_context()
        self.page = page
        self.action_buttons.clear()
        self.selected = None
        for cid in tuple(self.cards):
            self._remove(cid)
        self.drawlist_size = None
        self.visual_key = None
        self.layout_dirty = True
        self.layout_size = None
        self.clear_mobile_texture()
        dpg.delete_item("body", children_only=True)
        old = getattr(self, "poster_scene_texture", None)
        if old is not None and dpg.does_item_exist(old):
            dpg.delete_item(old)
        self.poster_scene_texture = None
        self.poster_drag = None
        dpg.set_value("heading", page)
        dpg.set_value("version-label", "Version " + __version__)
        if dpg.does_item_exist("catalog-subtitle"):
            dpg.configure_item(
                "catalog-subtitle", show=page in ("Catalog", "Inventory")
            )
            dpg.bind_item_font(
                "catalog-subtitle", self.label_font if page == "Catalog" else self.font
            )
            dpg.set_value(
                "catalog-subtitle",
                "Physical copy inventory" if page == "Inventory" else "Your collection",
            )
        grid = page in ("Dashboard", "Catalog")
        dpg.configure_item("grid", show=grid)
        dpg.configure_item("body", show=not grid)
        for t in ("dash-top", "dash-bottom"):
            dpg.configure_item(t, show=page == "Dashboard")
        dpg.configure_item("search", show=page not in ("Settings", "About", "Update"))
        dpg.configure_item(
            "search-icon", show=page not in ("Settings", "About", "Update")
        )
        dpg.configure_item("filter-panel", show=page in ("Catalog", "Inventory"))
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
            if t == "refresh":
                visible = False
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
        if self._modal_open():
            return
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

    def _keep_dialogs_visible(self):
        sizes = getattr(self, "_dialog_sizes", {})
        active = [
            tag for tag in sizes if dpg.does_item_exist(tag) and dpg.is_item_shown(tag)
        ]
        if not active:
            return
        vw, vh = client_size(self.hwnd, allow_closed=True)
        if vw <= 100 or vh <= 100:
            return
        for tag in active:
            state = dpg.get_item_state(tag)
            x, y = state.get("pos", (0, 0))
            w, h = state.get("rect_size", (0, 0))
            if not w or not h:
                continue
            preferred_w, preferred_h, autosize = sizes[tag]
            width = min(w if autosize else preferred_w, vw - 8)
            height = min(h if autosize else preferred_h, vh - 8)
            pos = ((vw - width) // 2, (vh - height) // 2)
            changes = {}
            if not autosize and width != w:
                changes["width"] = width
            if not autosize and height != h:
                changes["height"] = height
            maximum = (vw - 8, vh - 8)
            if tuple(dpg.get_item_configuration(tag)["max_size"]) != maximum:
                changes["max_size"] = maximum
            if pos != (x, y):
                changes["pos"] = pos
            if changes:
                dpg.configure_item(tag, **changes)

    def frame(self):
        if self.ready:
            self.refresh_navigation()
            self.poll_workflows()
            self.poll_mobile()
        if not self.ready or self.page in ("Catalog", "Dashboard"):
            super().frame()
        else:
            self.pacer.wait(active=False)
            dpg.run_callbacks(dpg.get_callback_queue() or [])
            self._shell_layout()
            dpg.render_dearpygui_frame()
        if self.ready and dpg.is_dearpygui_running():
            self._keep_dialogs_visible()

    def accent_text(self):
        return cr.rgb(
            ACCENTS[self.session._accent_name][2 if self.appearance == "Dark" else 1]
        )

    def refresh_navigation(self):
        for item, was_hovered in tuple(self.action_buttons.items()):
            if not dpg.does_item_exist(item):
                self.action_buttons.pop(item)
                continue
            hovered = dpg.is_item_hovered(item)
            if hovered != was_hovered:
                self.action_buttons[item] = hovered
                dpg.configure_item(
                    item,
                    tint_color=(220, 220, 220, 255)
                    if hovered
                    else (255, 255, 255, 255),
                )
        mx, my = dpg.get_mouse_pos(local=False)
        width = 44 if self.collapsed else 186
        for i, p in enumerate(PAGES):
            tag = "nav-" + p
            y = 85 + i * 50
            hovered = 12 <= mx < 12 + width and y <= my < y + 43
            state = "active" if p == self.page else "hover" if hovered else "normal"
            key = (p, self.collapsed, state)
            if self.nav_state.get(p) == key:
                continue
            self.nav_state[p] = key
            dpg.configure_item(
                tag, texture_tag=self.nav_textures[key], width=width, height=43
            )
            dpg.bind_item_theme(
                tag, self.nav_active if state == "active" else self.nav_normal
            )

    def styled_button(
        self,
        label,
        callback,
        *,
        primary=False,
        outline=False,
        danger=False,
        bold=False,
        **kwargs,
    ):
        button = dpg.add_button(label=label, callback=callback, **kwargs)
        if primary or outline or danger:
            dpg.bind_item_theme(
                button,
                self.primary_theme
                if primary
                else self.accent_outline
                if outline
                else self.danger_theme,
            )
        if primary or bold:
            dpg.bind_item_font(button, self.button_font)
        return button

    def icon_action(
        self,
        label,
        icon,
        callback,
        *,
        width,
        height=34,
        primary=False,
        outline=False,
        danger=False,
        tag=0,
    ):
        # Single pointer target; draw the icon and bold label in a cached transparent image.
        if not hasattr(self, "action_textures"):
            self.action_textures = {}
        fg = (
            "#ffffff"
            if primary
            else ("#f4f7fb" if self.appearance == "Dark" else "#243447")
        )
        accent = (
            "#ffffff"
            if primary
            else ACCENTS[self.session._accent_name][
                2 if self.appearance == "Dark" else 1
            ]
        )
        if danger:
            fg = accent = "#ffa8a1" if self.appearance == "Dark" else "#a72820"
        background = (
            ACCENTS[self.session._accent_name][0] if primary else tuple(cr.SURFACE)
        )
        border = accent if outline else tuple(cr.BORDER)
        key = (label, icon, width, height, fg, accent, background, border, primary)
        if key not in self.action_textures:
            img = Image.new("RGBA", (max(50, width), height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle(
                (0, 0, img.width - 1, img.height - 1),
                radius=8,
                fill=background,
                outline=None if primary else border,
                width=1,
            )
            font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 14)
            tw = draw.textlength(label, font=font)
            x = max(5, (width - tw - 30) / 2)
            y = (height - 20) / 2
            if icon in ("plus", "folder", "database", "book"):
                if icon == "plus":
                    draw.line((x + 3, y + 10, x + 17, y + 10), fill=accent, width=2)
                    draw.line((x + 10, y + 3, x + 10, y + 17), fill=accent, width=2)
                elif icon == "folder":
                    draw.polygon(
                        [
                            (x + 2, y + 5),
                            (x + 8, y + 5),
                            (x + 10, y + 8),
                            (x + 19, y + 8),
                            (x + 19, y + 18),
                            (x + 2, y + 18),
                            (x + 2, y + 5),
                        ],
                        fill=accent,
                    )
                    draw.line((x + 4, y + 11, x + 17, y + 11), fill=fg, width=1)
                elif icon == "database":
                    draw.rounded_rectangle(
                        (x + 2, y + 4, x + 18, y + 18), radius=3, fill=accent
                    )
                    draw.ellipse(
                        (x + 2, y + 1, x + 18, y + 8), fill=accent, outline=fg, width=1
                    )
                    draw.line((x + 3, y + 5, x + 3, y + 16), fill=accent, width=2)
                    draw.line((x + 17, y + 5, x + 17, y + 16), fill=accent, width=2)
                    draw.arc((x + 2, y + 5, x + 18, y + 13), 0, 180, fill=fg, width=1)
                    draw.arc((x + 2, y + 10, x + 18, y + 18), 0, 180, fill=fg, width=1)
                else:
                    draw.rectangle(
                        (x + 1, y + 3, x + 19, y + 17), outline=accent, width=2
                    )
                    draw.line((x + 10, y + 3, x + 10, y + 17), fill=accent, width=2)
            else:
                mask = render_svg_icon(
                    resource_path("assets", icon), frame_size=22, content_size=22
                )
                if mask is not None:
                    ico = Image.new("RGBA", mask.size, accent)
                    ico.putalpha(mask.convert("RGBA").getchannel("A"))
                    img.alpha_composite(ico, (round(x), round(y)))
            bb = draw.textbbox((0, 0), label, font=font)
            draw.text(
                (x + 27, (height - (bb[3] - bb[1])) / 2 - bb[1]),
                label,
                font=font,
                fill=fg,
            )
            self.action_textures[key] = dpg.add_static_texture(
                img.width,
                img.height,
                array("f", [v / 255 for v in img.tobytes()]),
                parent="textures",
            )
        b = dpg.add_image_button(
            self.action_textures[key],
            tag=tag,
            width=max(50, width),
            height=height,
            callback=callback,
        )
        dpg.bind_item_theme(
            b,
            self.primary_image_theme
            if primary
            else self.outline_image_theme
            if outline
            else self.image_button_theme,
        )
        self.action_buttons[b] = False
        return b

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
            parent=parent, header_row=False, policy=dpg.mvTable_SizingStretchSame
        ):
            for _ in items:
                dpg.add_table_column()
            with dpg.table_row():
                for label, value in items:
                    with dpg.child_window(
                        width=-1,
                        height=83,
                        border=True,
                        no_scrollbar=True,
                        no_scroll_with_mouse=True,
                    ) as panel:
                        dpg.bind_item_theme(panel, self.metric_theme)
                        dpg.bind_item_font(dpg.add_text(label), self.label_font)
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
        with self.panel(80, parent="dash-top", scroll=False) as quick:
            self.heading("Quick actions", quick)
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
                for _ in range(4):
                    dpg.add_table_column()
                with dpg.table_row():
                    width = max(
                        115,
                        (
                            client_size(self.hwnd)[0]
                            - (86 if self.collapsed else 228)
                            - 91
                        )
                        // 4,
                    )
                    for label, icon, callback, primary in (
                        (
                            "Add a Book",
                            "icon-acquisitions.svg",
                            lambda: self.workflow("add"),
                            True,
                        ),
                        (
                            "Open Catalog",
                            "icon-catalog.svg",
                            lambda: self.show("Catalog"),
                            False,
                        ),
                        (
                            "Open Poster Folder",
                            "folder",
                            self.session._open_poster_folder,
                            False,
                        ),
                        (
                            "Back Up Now",
                            "database",
                            lambda: self.workflow("backup"),
                            False,
                        ),
                    ):
                        self.icon_action(
                            label,
                            icon,
                            callback,
                            width=width,
                            primary=primary,
                            outline=not primary,
                        )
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
        from bookledger.ui.status_colors import (
            INVENTORY_STATUS_COLORS,
            status_color_for_theme,
        )

        dpg.delete_item("body", children_only=True)
        self.inventory_rows = {}
        if not hasattr(self, "inventory_cell_themes"):
            self.inventory_cell_themes = {}
        with self.panel(-1, parent="body", scroll=False):
            with dpg.table(
                header_row=True,
                sortable=True,
                resizable=True,
                scrollX=True,
                scrollY=True,
                height=-1,
                clipper=True,
                row_background=True,
                policy=dpg.mvTable_SizingFixedFit,
                callback=self.sort_inventory,
                tag="inventory-table",
                freeze_rows=1,
            ):
                dpg.bind_item_theme("inventory-table", self.table_theme)
                for field, label, width in zip(
                    FIELDS, HEADINGS, (100, 72, 245, 170, 120, 105, 105, 115, 110, 112)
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
                for i, row in enumerate(self.rows):
                    cid = row["copy_id"]
                    self.inventory_rows[cid] = i
                    color = cr.rgb(
                        status_color_for_theme(
                            INVENTORY_STATUS_COLORS[row["status"]],
                            self.session._active_theme,
                        )
                    )
                    if color not in self.inventory_cell_themes:
                        with dpg.theme() as theme:
                            with dpg.theme_component(dpg.mvSelectable):
                                for key in ("Header", "HeaderHovered", "HeaderActive"):
                                    dpg.add_theme_color(
                                        getattr(dpg, "mvThemeCol_" + key), (0, 0, 0, 0)
                                    )
                                dpg.add_theme_color(dpg.mvThemeCol_Text, color)
                        self.inventory_cell_themes[color] = theme
                    with dpg.table_row(height=30):
                        for field in FIELDS:
                            v = row.get(field)
                            if field == "title":
                                v = combined_title(v, row.get("subtitle"))
                            elif field == "display_price_minor":
                                v = self.session.money(v)
                            rid = dpg.add_selectable(
                                label=str(v if v is not None else ""),
                                user_data=cid,
                                tag=f"inventory-row-{cid}"
                                if field == "copy_code"
                                else 0,
                                callback=self.inventory_select_cell,
                            )
                            dpg.bind_item_theme(
                                rid,
                                self.inventory_cell_themes[color]
                                if field != "copy_code"
                                else self.select_theme,
                            )
                            dpg.bind_item_handler_registry(
                                rid, "inventory-row-handlers"
                            )
                    if cid == self.selected:
                        dpg.highlight_table_row(
                            "inventory-table", i, self.row_highlight()
                        )
        dpg.configure_item("edit", enabled=self.selected is not None)

    def row_highlight(self):
        return cr.rgb("#1b4650" if self.appearance == "Dark" else "#c2e3e1")

    def inventory_select_cell(self, sender, _, cid):
        if dpg.does_item_exist(sender):
            dpg.set_value(sender, False)
        self.select_row(cid)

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
        if self.selected in self.inventory_rows:
            dpg.unhighlight_table_row(
                "inventory-table", self.inventory_rows[self.selected]
            )
        self.selected = cid
        if cid in self.inventory_rows:
            dpg.highlight_table_row(
                "inventory-table", self.inventory_rows[cid], self.row_highlight()
            )
        dpg.configure_item("edit", enabled=cid in self.inventory_rows)

    def acquisitions(self):
        with dpg.child_window(
            parent="body", width=-1, height=160, border=True, no_scrollbar=True
        ) as panel:
            dpg.bind_item_theme(panel, self.metric_theme)
            self.heading("Catalog intake", panel)
            dpg.add_text(
                "Add one physical copy at a time, with a dedicated photo and its own valuation.",
                wrap=850,
            )
            self.icon_action(
                "Add a book",
                "plus",
                lambda: self.workflow("add"),
                width=130,
                primary=True,
            )
            dpg.add_text("Tip: use Ctrl+N from anywhere in BookLedger to start intake.")
        dpg.add_spacer(parent="body", height=8)
        with dpg.child_window(
            parent="body", width=-1, height=180, border=True, no_scrollbar=True
        ) as panel:
            dpg.bind_item_theme(panel, self.metric_theme)
            self.heading("Intake rules", panel)
            for line in (
                "ISBN is optional; ISBN-10/13 check digits are validated with manual override.",
                "The seven required inputs must be valid before a copy can be saved.",
                "Metadata categories outside your approved genre list must be recategorized.",
                "Photos are compressed and stored in the portable BookLedger data folder.",
            ):
                dpg.add_text(line, bullet=True, wrap=850)
        dpg.add_spacer(parent="body", height=8)
        with dpg.child_window(
            parent="body", width=-1, height=134, border=True, no_scrollbar=True
        ) as panel:
            dpg.bind_item_theme(panel, self.metric_theme)
            self.heading("Add Books Using Mobile App", panel)
            dpg.add_text(
                "Scan ISBN barcodes and capture book photos using the BookLedger Android companion. Transfer individual books or batches directly to your desktop library.",
                wrap=900,
            )
            self.icon_action(
                "Mobile App Setup",
                "setup-phone.svg",
                self.open_mobile_settings,
                width=166,
            )

    def sales(self):
        rows = self.session.catalog.list_sales()
        with self.panel(53, parent="body", scroll=False) as panel:
            self.heading(
                "Sale History · Revenue "
                + self.session.money(self.session.reports.sales_revenue()),
                panel,
            )
        if self.sale_key:
            rows = sorted(
                rows,
                key=lambda r: presentation._sales_sort_key(self.sale_key, r),
                reverse=self.sale_reverse,
            )
        else:
            rows = presentation._default_sales_order(rows)
        self.sale_rows = {}
        self.selected_sale = None
        dpg.add_spacer(parent="body", height=4)
        with self.panel(-1, parent="body", scroll=False):
            with dpg.table(
                header_row=True,
                sortable=True,
                resizable=True,
                scrollY=True,
                scrollX=False,
                height=-1,
                row_background=True,
                policy=dpg.mvTable_SizingStretchProp,
                freeze_rows=1,
                clipper=True,
                callback=self.sort_sales,
                tag="sales-table",
            ):
                dpg.bind_item_theme("sales-table", self.table_theme)
                for key, label, width in zip(
                    ("code", "title", "author", "sale_date", "sale_price"),
                    ("Copy ID", "Title", "Author", "Date Sold", "Price"),
                    (140, 275, 180, 150, 150),
                ):
                    dpg.add_table_column(
                        label=label,
                        user_data=key,
                        width_stretch=True,
                        init_width_or_weight=width,
                        default_sort=key == self.sale_key,
                        prefer_sort_descending=key == self.sale_key
                        and self.sale_reverse,
                    )
                for i, row in enumerate(rows):
                    sid = row["sale_id"]
                    self.sale_rows[sid] = i
                    with dpg.table_row(height=31):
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
                            rid = dpg.add_selectable(
                                label=str(v),
                                callback=self.sales_select_cell,
                                user_data=(sid, row["copy_id"]),
                            )
                            dpg.bind_item_theme(rid, self.select_theme)
                            dpg.bind_item_handler_registry(rid, "sales-row-handlers")
        dpg.set_value("count", f"{len(rows)} sale records")

    def sales_select_cell(self, sender, _, identity):
        if self.page != "Sale History":
            return
        dpg.set_value(sender, False)
        if self.selected_sale in self.sale_rows:
            dpg.unhighlight_table_row("sales-table", self.sale_rows[self.selected_sale])
        self.selected_sale = identity[0]
        dpg.highlight_table_row(
            "sales-table", self.sale_rows[self.selected_sale], self.row_highlight()
        )

    def sales_double(self, sender, data):
        item = data[1] if isinstance(data, (tuple, list)) else data
        if self.page == "Sale History" and dpg.does_item_exist(item):
            self.workflow("details", dpg.get_item_user_data(item)[1])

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
        with self.panel(134, parent="body", scroll=False) as panel:
            self.heading("Inventory Summary", panel)
            self.metric_row(
                panel,
                [
                    (k, counts.get(k, 0))
                    for k in (
                        "Total copies",
                        "Distinct Titles",
                        "Available",
                        "Not for Sale",
                        "Listed",
                        "Sold",
                    )
                ],
            )
        dpg.add_spacer(parent="body", height=7)
        vals = self.session.reports.inventory_valuation()
        with self.panel(134, parent="body", scroll=False) as panel:
            self.heading("Inventory Valuation", panel)
            self.metric_row(
                panel,
                [
                    (n, self.session.money(vals[k]))
                    for n, k in (
                        ("Total Library Value", "total_library_value"),
                        ("Expected Revenue", "expected_revenue"),
                        ("Sales Revenue", "sales_revenue"),
                    )
                ],
            )
        dpg.add_spacer(parent="body", height=7)
        height = max(280, client_size(self.hwnd)[1] - 408)
        with self.panel(height, parent="body") as panel:
            with dpg.group(horizontal=True):
                with dpg.child_window(width=142, height=-1, border=False):
                    for name in (
                        "Monthly Revenue",
                        "Genre",
                        "Format",
                        "Condition",
                        "Location",
                    ):
                        dpg.add_button(
                            label=name,
                            width=-1,
                            height=31,
                            tag="report-" + name,
                            callback=lambda s, a, u: self.report_select(u),
                            user_data=name,
                        )
                dpg.add_child_window(tag="chart", height=-1, width=-1, border=False)
        self.report_select(self.report_view)
        dpg.set_value("count", "Ready")

    def report_select(self, name):
        from calendar import monthrange

        self.report_view = name
        dpg.delete_item("chart", children_only=True)
        for item in ("Monthly Revenue", "Genre", "Format", "Condition", "Location"):
            dpg.bind_item_theme(
                "report-" + item, self.primary_theme if item == name else 0
            )
            dpg.bind_item_font(
                "report-" + item, self.button_font if item == name else self.font
            )
        self.heading(name if name == "Monthly Revenue" else "Books by " + name, "chart")
        vw, vh = client_size(self.hwnd)
        width = max(300, vw - (86 if self.collapsed else 228) - 210)
        if name == "Monthly Revenue":
            # Full-width navigation row; centered month and right-aligned Next.
            with dpg.group(parent="chart", horizontal=True):
                self.styled_button(
                    "Previous", lambda: self.report_shift(-1), width=75, height=30
                )
                month = self.report_month.strftime("%B %Y")
                dpg.add_spacer(
                    width=max(
                        0,
                        (width - 163 - int(self._measure(month, self.button_font)))
                        // 2,
                    )
                )
                dpg.bind_item_font(dpg.add_text(month), self.button_font)
                dpg.add_spacer(
                    width=max(
                        0,
                        (width - 163 - int(self._measure(month, self.button_font)))
                        // 2,
                    )
                )
                self.styled_button(
                    "Next", lambda: self.report_shift(1), width=52, height=30
                )
            days = monthrange(self.report_month.year, self.report_month.month)[1]
            items = self.session.reports.monthly_revenue(
                self.report_month.year, self.report_month.month
            )
            values = [items.get(day, 0) for day in range(1, days + 1)]
            height = max(200, vh - 535)
            left = 118
            right = width - 15
            top = 12
            bottom = height - 40
            maximum = max(1, max(values))
            canvas = dpg.add_drawlist(
                width, height, parent="chart", tag="chart-drawing"
            )
            for i in range(5):
                y = bottom - (bottom - top) * i / 4
                label = self.session.money(round(maximum * i / 4))
                dpg.draw_line((left, y), (right, y), color=cr.BORDER, parent=canvas)
                dpg.draw_text(
                    (max(2, left - 8 - self._measure(label, self.small_font)), y - 7),
                    label,
                    size=14,
                    color=cr.MUTED,
                    parent=canvas,
                )
            step = (right - left) / days
            for i, v in enumerate(values, 1):
                x = left + (i - 0.5) * step
                if v:
                    dpg.draw_rectangle(
                        (x - step * 0.30, bottom - (bottom - top) * v / maximum),
                        (x + step * 0.30, bottom),
                        color=self.accent_text(),
                        fill=self.accent_text(),
                        parent=canvas,
                    )
                if i in (1, 5, 10, 15, 20, 25, days):
                    dpg.draw_text(
                        (x - 5, bottom + 7),
                        str(i),
                        size=14,
                        color=cr.MUTED,
                        parent=canvas,
                    )
            dpg.draw_text(
                ((left + right) / 2 - 12, height - 18),
                "Day",
                size=17,
                color=cr.TEXT,
                parent=canvas,
            )
        else:
            k = name.lower()
            rows = self.session.reports.copy_breakdown(k)
            if not rows:
                dpg.add_text("No data for this selection", parent="chart")
                return
            labels = [str(r[k]) for r in rows]
            values = [r["copy_count"] for r in rows]
            left = min(
                width // 2,
                max(
                    140,
                    int(max(self._measure(label, self.font) for label in labels)) + 18,
                ),
            )
            right = width - 45
            step = 33
            bar = 17
            top = 10
            height = top + len(rows) * step + 47
            maximum = max(1, max(values))
            canvas = dpg.add_drawlist(
                width, height, parent="chart", tag="chart-drawing"
            )
            for i, (label, value) in enumerate(zip(labels, values)):
                y = top + i * step
                dpg.draw_text(
                    (max(2, left - 10 - self._measure(label, self.font)), y + 2),
                    label,
                    size=17,
                    color=cr.TEXT,
                    parent=canvas,
                )
                end = left + (right - left) * value / maximum
                dpg.draw_rectangle(
                    (left, y + 4),
                    (end, y + 4 + bar),
                    fill=self.accent_text(),
                    color=self.accent_text(),
                    parent=canvas,
                )
                dpg.draw_text(
                    (end + 6, y + 3), str(value), size=15, color=cr.TEXT, parent=canvas
                )
            y = top + len(rows) * step + 5
            dpg.draw_line((left, y), (right, y), color=cr.MUTED, parent=canvas)
            for i in range(7):
                x = left + (right - left) * i / 6
                dpg.draw_text(
                    (x - 6, y + 5),
                    str(round(maximum * i / 6)),
                    size=14,
                    color=cr.MUTED,
                    parent=canvas,
                )
            dpg.draw_text(
                ((left + right) / 2 - 18, y + 24),
                "Count",
                size=17,
                color=cr.TEXT,
                parent=canvas,
            )

    def report_shift(self, n):
        target = presentation._month_shift(self.report_month, n)
        earliest = self.session.reports.earliest_recorded_book_date()
        if target <= date.today().replace(day=1) and (
            not earliest or target >= earliest.replace(day=1)
        ):
            self.report_month = target
            self.report_select(self.report_view)

    def provider_rows(self):
        from bookledger.provider_registry import PROVIDERS_BY_ID

        dpg.delete_item("provider-list", children_only=True)
        with dpg.table(
            parent="provider-list",
            header_row=False,
            policy=dpg.mvTable_SizingStretchProp,
        ):
            dpg.add_table_column(init_width_or_weight=1.1)
            dpg.add_table_column(init_width_or_weight=1.1)
            dpg.add_table_column(width_fixed=True, init_width_or_weight=64)
            for index, pid in enumerate(self.settings_order):
                with dpg.table_row():
                    dpg.add_checkbox(
                        label=PROVIDERS_BY_ID[pid].name,
                        default_value=self.settings_enabled.get(pid, False),
                        callback=lambda s, a, u: self.settings_enabled.__setitem__(
                            u, a
                        ),
                        user_data=pid,
                    )
                    dpg.add_text("Implemented")
                    with dpg.group(horizontal=True, horizontal_spacing=2):
                        for label, direction in (("↑", -1), ("↓", 1)):
                            dpg.add_button(
                                label=label,
                                width=29,
                                enabled=0
                                <= index + direction
                                < len(self.settings_order),
                                callback=lambda s, a, u: self.provider_move(*u),
                                user_data=(pid, direction),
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

    def preference_prompt(self, kind, action, current):
        if action != "Add" and not current:
            return
        if dpg.does_item_exist("pref-dialog"):
            dpg.delete_item("pref-dialog")
        with self._dialog_window(
            tag="pref-dialog",
            label=action + " " + kind,
            width=450,
            height=170,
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
            self.preference_rows(kind)
        except Exception as exc:
            dpg.set_value("pref-error", str(exc))

    def reset_colors(self):

        cr.PAGE, cr.SURFACE, cr.BORDER, cr.PREVIEW_BG, cr.TEXT, cr.MUTED = map(
            cr.rgb,
            ("#18212c", "#213142", "#395064", "#152432", "#edf3fa", "#bfd0df")
            if self.appearance == "Dark"
            else ("#f3f6fa", "#ffffff", "#cedce6", "#edf3f7", "#243447", "#465d73"),
        )
        cr.TEAL = cr.rgb(ACCENTS[self.session._accent_name][0])
        self.card_title_color = self.accent_text()
        dpg.set_value("outline-border", self.card_title_color)
        if dpg.does_item_exist("link-color"):
            dpg.set_value("link-color", self.card_title_color)
        dpg.set_value("outline-bg", cr.SURFACE)
        dpg.configure_item("search-icon", tint_color=cr.TEXT)
        for attr in (
            "primary_image_theme",
            "outline_image_theme",
            "image_button_theme",
        ):
            dpg.set_value(attr + "-bg", (0, 0, 0, 0))
            dpg.set_value(
                attr + "-border",
                (0, 0, 0, 0),
            )

        dpg.set_value(
            "danger-text", cr.rgb("#ffa8a1" if self.appearance == "Dark" else "#a72820")
        )
        for tag in ("nav-hover-color", "nav-active-color", "nav-active-hover-color"):
            dpg.set_value(tag, cr.TEAL)
        dpg.set_value("primary-bg", cr.TEAL)
        dpg.set_value("primary-hover", cr.TEAL)
        dpg.set_value("metric-bg", cr.SURFACE)
        dpg.set_value("metric-border", cr.BORDER)
        self._theme()
        self.show(self.page)
        if self.page == "Settings":
            self.settings_select(5)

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
        vw, vh = client_size(self.hwnd)
        workspace = vw - (86 if self.collapsed else 228) - 18
        middle = max(310, workspace - 380)
        height = max(360, vh - 300)
        self.poster_canvas_size = (middle - 18, height - 16)
        with self.panel(88, parent="poster-preview") as panel:
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
                for _ in range(4):
                    dpg.add_table_column()
                with dpg.table_row():
                    for label, callback in (
                        ("Upload Background", self.poster_upload),
                        ("Save as New Template", self.poster_save),
                        ("Discard Template", self.poster_discard),
                        ("Open Poster Folder", self.session._open_poster_folder),
                    ):
                        self.styled_button(
                            label,
                            callback,
                            primary=label == "Save as New Template",
                            danger=label == "Discard Template",
                            width=-1,
                            height=30,
                        )
            with dpg.group(horizontal=True):
                self.heading("Select Template", dpg.top_container_stack())
                dpg.add_combo(
                    [r["name"] for r in self.template_rows],
                    tag="poster-select",
                    width=-1,
                    default_value=row["name"] if row else "",
                    callback=self.poster_select,
                )
        dpg.add_spacer(parent="poster-preview", height=8)
        with dpg.group(parent="poster-preview", horizontal=True):
            with dpg.child_window(
                width=200, height=height, border=True, tag="poster-left"
            ) as panel:
                dpg.bind_item_theme(panel, self.metric_theme)
                self.heading("Add field", panel)
                for field in POSTER_FIELDS:
                    button = dpg.add_button(
                        label=field,
                        width=-1,
                        callback=lambda s, a, u: self.poster_add(u),
                        user_data=field,
                    )
                    with dpg.drag_payload(
                        parent=button, drag_data=field, payload_type="POSTER_FIELD"
                    ):
                        dpg.add_text(field)
                dpg.add_text(
                    "Drag a field onto the canvas, or click to add it.", wrap=178
                )
            with dpg.child_window(
                width=middle,
                height=height,
                border=True,
                tag="poster-middle",
                payload_type="POSTER_FIELD",
                drop_callback=self.poster_drop,
            ) as panel:
                dpg.bind_item_theme(panel, self.metric_theme)
                dpg.add_drawlist(
                    *self.poster_canvas_size,
                    tag="poster-canvas",
                )
            with dpg.child_window(
                width=-1, height=height, border=True, tag="poster-right"
            ) as panel:
                dpg.bind_item_theme(panel, self.metric_theme)
                self.heading("Selected element", panel)
                dpg.add_text("Font size")
                dpg.add_input_int(
                    default_value=28,
                    min_value=8,
                    max_value=160,
                    min_clamped=True,
                    max_clamped=True,
                    width=-1,
                    tag="poster-font",
                    callback=self.poster_font,
                )
                self.styled_button(
                    "Remove element", self.poster_remove, danger=True, width=-1
                )
                dpg.add_text(
                    "Drag a field to move it. Drag its lower-right handle to resize it.",
                    wrap=145,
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
        width, height = self.poster_canvas_size
        h = height - 20
        w = min(width - 20, round(h * 0.8))
        x0, y0 = (width - w) // 2, (height - h) // 2
        if self.poster_ref:
            try:
                with Image.open(
                    self.session.posters.resolve_background(self.poster_ref)
                ) as img:
                    image = img.convert("RGBA")
                    image.thumbnail((width - 20, height - 20))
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
                (
                    (width - dpg.get_text_size("Poster canvas", font=self.font)[0]) / 2,
                    (height - 20) / 2,
                ),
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

    def poster_drop(self, sender, field):
        if not self.poster_ref:
            return
        before = len(self.poster_elements)
        self.poster_add(field)
        if len(self.poster_elements) > before:
            x, y = self.poster_point()
            element = self.poster_elements[-1]
            element["x"] = min(max(0, x), 1 - element["w"])
            element["y"] = min(max(0, y), 1 - element["h"])
            self.poster_draw_elements()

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
        import webbrowser
        from bookledger.services.updates import REPOSITORY_URL

        if not hasattr(self, "about_logo"):
            image = Image.open(resource_path("assets", "icon.ico")).convert("RGBA")
            image.thumbnail((42, 42))
            self.about_logo = dpg.add_static_texture(
                image.width,
                image.height,
                array("f", [v / 255 for v in image.tobytes()]),
                parent="textures",
            )
        vw, vh = client_size(self.hwnd)
        workspace = vw - (86 if self.collapsed else 228) - 40
        with self.panel(91, parent="body", scroll=False):
            with dpg.group(horizontal=True):
                dpg.add_image(self.about_logo, width=42, height=42)
                with dpg.group():
                    title = dpg.add_text("BookLedger", color=self.accent_text())
                    dpg.bind_item_font(title, self.heading_font)
                    subtitle = (
                        "Version "
                        + __version__
                        + " · Personal book collection and inventory manager"
                    )
                    dpg.add_text(subtitle)
                dpg.add_spacer(
                    width=max(
                        5, workspace - 220 - int(self._measure(subtitle, self.font))
                    )
                )
                with dpg.group():
                    dpg.add_spacer(height=19)
                    self.styled_button(
                        "Project on GitHub",
                        self.session._open_github,
                        width=160,
                        height=30,
                        bold=True,
                    )
        dpg.add_spacer(parent="body", height=7)
        height = max(260, client_size(self.hwnd)[1] - 348)
        with self.panel(height, parent="body", scroll=False) as panel:
            self.heading("BookLedger User Guide", panel)
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
                for _ in range(4):
                    dpg.add_table_column()
                with dpg.table_row():
                    for index, (title, icon) in enumerate(
                        (
                            ("Adding Books", "icon-acquisitions.svg"),
                            ("Catalog and Inventory", "icon-catalog.svg"),
                            ("Sales and Reports", "icon-sale history.svg"),
                            ("Settings", "icon-settings.svg"),
                        ),
                        1,
                    ):
                        self.icon_action(
                            title,
                            icon,
                            partial(self.about_select, index),
                            width=max(133, (workspace - 50) // 4),
                            outline=True,
                            height=38,
                        )
            name, title, blocks = ABOUT_GUIDE_PAGES[self.about_index]
            with dpg.group(horizontal=True):
                if name in self.icons:
                    dpg.add_image(self.icons[name], width=28, height=28)
                self.heading(title, dpg.top_container_stack())
                dpg.add_text(f"Page {self.about_index + 1} of {len(ABOUT_GUIDE_PAGES)}")
            with dpg.child_window(width=-1, height=max(95, height - 170), border=False):
                for kind, label, value in blocks:
                    if kind == "note":
                        with self.panel(88, scroll=False) as note:
                            with dpg.theme() as note_theme:
                                with dpg.theme_component(dpg.mvChildWindow):
                                    dpg.add_theme_color(
                                        dpg.mvThemeCol_ChildBg,
                                        cr.rgb(
                                            "#16364b"
                                            if self.appearance == "Dark"
                                            else "#e3f0fa"
                                        ),
                                    )
                                    dpg.add_theme_style(
                                        dpg.mvStyleVar_WindowPadding, 10, 7
                                    )
                            dpg.bind_item_theme(note, note_theme)
                            if label:
                                self.heading(label, note)
                            dpg.add_text(str(value), wrap=max(210, workspace - 60))
                    elif kind == "bullet":
                        dpg.add_text(
                            (label + " " if label else "") + str(value),
                            bullet=True,
                            wrap=max(210, workspace - 50),
                        )
                        dpg.add_spacer(height=9)
                    elif isinstance(value, str):
                        if label:
                            self.heading(label, dpg.top_container_stack())
                        dpg.add_text(value, wrap=max(210, workspace - 50))
                        dpg.add_spacer(height=9)
                    else:
                        for a, b in value:
                            dpg.add_text(
                                a + " " + b, wrap=max(210, workspace - 50), bullet=True
                            )
            with dpg.group(horizontal=True):
                dpg.add_spacer(
                    width=max(
                        12,
                        (
                            client_size(self.hwnd)[0]
                            - (86 if self.collapsed else 228)
                            - 200
                        )
                        // 2,
                    )
                )
                if not hasattr(self, "guide_nav_theme"):
                    with dpg.theme() as self.guide_nav_theme:
                        with dpg.theme_component(dpg.mvButton):
                            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 8)
                back = dpg.add_button(
                    label="Back",
                    height=32,
                    width=56,
                    callback=lambda: self.about_shift(-1),
                    enabled=self.about_index > 0,
                )
                dpg.bind_item_theme(back, self.guide_nav_theme)
                dpg.bind_item_theme(
                    dpg.add_button(
                        label="Next",
                        height=32,
                        width=56,
                        callback=lambda: self.about_shift(1),
                        enabled=self.about_index < len(ABOUT_GUIDE_PAGES) - 1,
                    ),
                    self.primary_theme,
                )
        dpg.add_spacer(parent="body", height=7)
        with self.panel(105, parent="body", scroll=False) as panel:
            self.heading("License and credits", panel)
            dpg.add_text("Original source © 2026 hectordoesgorug — MIT License.")
            with dpg.group(horizontal=True):
                if not hasattr(self, "link_theme"):
                    with dpg.theme() as self.link_theme:
                        with dpg.theme_component(dpg.mvSelectable):
                            dpg.add_theme_color(
                                dpg.mvThemeCol_Text,
                                self.accent_text(),
                                tag="link-color",
                            )
                            for name in ("Header", "HeaderHovered", "HeaderActive"):
                                dpg.add_theme_color(
                                    getattr(dpg, "mvThemeCol_" + name), (0, 0, 0, 0)
                                )
                for label, path in (
                    ("LICENSE", "LICENSE"),
                    ("THIRD PARTY NOTICES", "THIRD_PARTY_NOTICES.md"),
                ):
                    item = dpg.add_selectable(
                        label=label,
                        width=int(self._measure(label, self.font)) + 16,
                        user_data=path,
                        callback=lambda sender, a, u: (
                            dpg.set_value(sender, False),
                            webbrowser.open(REPOSITORY_URL + "/blob/main/" + u),
                        ),
                    )
                    dpg.bind_item_theme(item, self.link_theme)

    def about_select(self, index):
        self.about_index = max(0, min(len(ABOUT_GUIDE_PAGES) - 1, index))
        dpg.delete_item("body", children_only=True)
        self.about()

    def about_shift(self, n):
        self.about_select(self.about_index + n)

    def update_page(self):
        height = max(500, client_size(self.hwnd)[1] - 110)
        with self.panel(height, parent="body") as panel:
            self.heading("BookLedger Update", panel)
            dpg.add_text(
                "Installed: " + __version__ + "   Available: not checked",
                tag="update-versions",
            )
            dpg.add_text(
                "Check the official BookLedger GitHub releases when ready.",
                tag="update-message",
                wrap=850,
            )
            self.heading("Release notes", panel)
            dpg.add_input_text(
                tag="update-notes",
                multiline=True,
                readonly=True,
                width=-1,
                height=max(255, height - 178),
            )
            dpg.add_text("", tag="update-status", show=False)
            dpg.add_progress_bar(
                tag="update-progress", width=-1, default_value=0, show=False
            )
            with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
                for _ in range(5):
                    dpg.add_table_column()
                with dpg.table_row():
                    dpg.bind_item_theme(
                        dpg.add_button(
                            label="Check Again",
                            callback=self.update_check,
                            tag="update-check",
                            width=-1,
                        ),
                        self.primary_theme,
                    )
                    for label, action in (
                        ("Open Release Page", "update_open_release"),
                        ("Download & Verify", "update_download"),
                        ("Cancel Download", "update_cancel_download"),
                        ("Open Download Folder", "update_open_download_folder"),
                    ):
                        dpg.add_button(
                            label=label,
                            width=-1,
                            callback=lambda s, a, u: getattr(self, u)(),
                            user_data=action,
                            tag=action,
                            enabled=False,
                        )
        self.update_refresh_view()
        if not self.session.isolated and not getattr(self, "update_result", None):
            self.update_check()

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
        if (
            self._modal_open()
            or getattr(self, "_details_dismiss_frame", -1) == dpg.get_frame_count()
        ):
            return
        if self.page == "Inventory":
            return
        cid = self.card_at_pointer()
        if cid is not None:
            self.workflow("details", cid)

    def right_click(self, *_):
        if self._modal_open():
            return
        if self.page == "Inventory":
            return
        self.close_context()
        cid = self.card_at_pointer()
        if cid is None:
            return
        self.copy_context(cid)

    def inventory_context(self, sender, data):
        item = data[1] if isinstance(data, (tuple, list)) else data
        if self.page == "Inventory" and dpg.does_item_exist(item):
            self.select_row(dpg.get_item_user_data(item))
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
        vw, vh = client_size(self.hwnd)
        width, height = 190, 172
        x = max(0, min(x, vw - width - 4))
        y = max(0, min(y, vh - height - 4))
        if not hasattr(self, "context_menu_theme"):
            with dpg.theme() as self.context_menu_theme:
                with dpg.theme_component(dpg.mvAll):
                    dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 4, 4)
                    dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 0, 0)
                    dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 12, 1)
                    dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 0)
                    dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 0)
                    dpg.add_theme_style(dpg.mvStyleVar_ButtonTextAlign, 0, 0.5)
                    dpg.add_theme_color(dpg.mvThemeCol_Button, (0, 0, 0, 0))
            # The menu inherits theme-aware hover and text colors.
        with dpg.window(
            tag="copy-context",
            label=row["copy_code"],
            pos=(int(x), int(y)),
            width=width,
            height=height,
            autosize=False,
            no_title_bar=True,
            no_move=True,
            no_resize=True,
            no_scrollbar=True,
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
                    width=width - 8,
                    height=20,
                    enabled=enabled,
                    callback=lambda s, a, u: self.context_action(*u),
                    user_data=(action, cid),
                )
        dpg.bind_item_theme("copy-context", self.context_menu_theme)

    def context_action(self, action, cid):
        self.close_context()
        self.workflow(action, cid)

    def context_outside(self, *_):
        if (
            dpg.does_item_exist("details-dialog")
            and dpg.is_item_visible("details-dialog")
            and not dpg.does_item_exist("notice")
        ):
            x, y = dpg.get_mouse_pos(local=False)
            a, b = dpg.get_item_pos("details-dialog")
            w, h = dpg.get_item_rect_size("details-dialog")
            if w > 0 and h > 0 and not (a <= x < a + w and b <= y < b + h):
                self._details_dismiss_frame = dpg.get_frame_count()
                self.details_close()
            return
        if dpg.does_item_exist("copy-context"):
            x, y = dpg.get_mouse_pos(local=False)
            a, b = dpg.get_item_pos("copy-context")
            w, h = (
                dpg.get_item_width("copy-context"),
                dpg.get_item_height("copy-context"),
            )
            if not (a <= x < a + w and b <= y < b + h):
                self.close_context()

    def close_context(self):
        if dpg.does_item_exist("copy-context"):
            dpg.delete_item("copy-context")

    def details(self, cid):
        from PIL import ImageOps
        from bookledger.ui.status_colors import (
            INVENTORY_STATUS_COLORS,
            NEUTRAL_COLOR,
            status_color_for_theme,
        )

        row = self.session.catalog.get_copy_details(cid)
        if row is None:
            return
        self.details_close()
        accent = self.accent_text()
        price = self.session.money(row["display_price_minor"])
        copy_label = (
            f"Copy {row['display_copy_number']} of {row['display_copy_count']}"
            if "display_copy_number" in row and "display_copy_count" in row
            else f"Copy {row['copy_number']}"
        )
        status = row.get("status", "")
        theme = "bootstrap-dark" if self.appearance == "Dark" else "bootstrap-light"

        def centered(text, font, color=cr.TEXT):
            width = dpg.get_text_size(str(text), font=font)[0]
            with dpg.group(horizontal=True):
                dpg.add_spacer(width=max(0, (160 - width) / 2 - 6))
                dpg.bind_item_font(dpg.add_text(str(text), color=color), font)

        def field(label, value, *, title=False):
            if value is None or value == "":
                return
            with dpg.group(horizontal=True, horizontal_spacing=3):
                dpg.bind_item_font(dpg.add_text(label + ":"), self.button_font)
                label_width = dpg.get_text_size(label + ":", font=self.button_font)[0]
                value_tag = dpg.add_text(str(value), wrap=max(120, 395 - label_width))
                if title:
                    dpg.bind_item_font(value_tag, self.detail_title_font)
            dpg.add_spacer(height=1)

        with self._dialog_window(
            tag="details-dialog",
            label="View Details - " + row["copy_code"],
            width=650,
            height=650,
        ):
            dpg.bind_item_theme("details-dialog", self.form_window_theme)
            with self.panel(-1, scroll=False):
                self.heading("View Details", dpg.top_container_stack())
                dpg.add_spacer(height=4)
                with dpg.group(horizontal=True):
                    with dpg.child_window(
                        width=180, height=-43, border=False, no_scrollbar=True
                    ) as cover:
                        dpg.bind_item_theme(cover, self.metric_theme)
                        try:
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
                            with dpg.group(horizontal=True):
                                dpg.add_spacer(width=max(0, (160 - im.width) / 2 - 6))
                                dpg.add_image(self.details_texture)
                        except (OSError, TypeError, ValueError):
                            dpg.add_text("Photo unavailable")
                        dpg.add_spacer(height=3)
                        centered(row["copy_code"], self.button_font)
                        centered(
                            status,
                            self.button_font,
                            cr.rgb(
                                status_color_for_theme(
                                    INVENTORY_STATUS_COLORS.get(status, NEUTRAL_COLOR),
                                    theme,
                                )
                            ),
                        )
                        dpg.add_spacer(height=2)
                        centered(price, self.label_font, accent)
                    with self.panel(-43):
                        field("Title", row.get("title"), title=True)
                        for key, label in (
                            ("subtitle", "Subtitle"),
                            ("author", "Author"),
                            ("isbn", "ISBN"),
                            ("genre", "Genre"),
                            ("publisher", "Publisher"),
                            ("publication_year", "Publication Year"),
                            ("edition", "Edition"),
                            ("page_count", "Page Count"),
                            ("metadata_source", "Metadata"),
                        ):
                            field(label, row.get(key))
                        if row.get("srp_minor") is not None:
                            field(
                                "SRP (reference)", self.session.money(row["srp_minor"])
                            )
                        dpg.add_spacer(height=4)
                        self.heading("Copy information", dpg.top_container_stack())
                        dpg.add_spacer(height=8)
                        field("Physical Copy", copy_label)
                        for key, label in (
                            ("copy_id", "Internal Copy ID"),
                            ("copy_code", "Copy Code"),
                            ("format", "Format"),
                            ("condition", "Condition"),
                            ("location", "Location"),
                            ("status", "Status"),
                        ):
                            field(label, row.get(key))
                        field("Price", price)
                        if row.get("book_details"):
                            self.heading("Book Details", dpg.top_container_stack())
                            dpg.add_text(str(row["book_details"]), wrap=395)
                        dpg.add_spacer(height=6)
                        self.heading(
                            "Sale History / Void Log", dpg.top_container_stack()
                        )
                        dpg.add_text(
                            self.session._sale_history_text(
                                row.get("sale_history", [])
                            ),
                            wrap=395,
                        )
                with dpg.group(horizontal=True):
                    dpg.add_spacer(width=548)
                    self.styled_button(
                        "Close",
                        self.details_close,
                        primary=True,
                        width=58,
                        height=32,
                        tag="details-close",
                    )

    def details_close(self):
        if dpg.does_item_exist("details-dialog"):
            dpg.delete_item("details-dialog")
        tex = getattr(self, "details_texture", None)
        if tex and dpg.does_item_exist(tex):
            dpg.delete_item(tex)
        self.details_texture = None
