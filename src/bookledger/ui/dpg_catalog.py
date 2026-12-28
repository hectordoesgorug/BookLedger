"""Viewport-driven Dear PyGui Catalog rendering and bounded texture cache."""

from array import array
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
from pathlib import Path
import time

import dearpygui.dearpygui as dpg
from PIL import Image, ImageOps
from bookledger.ui.dpg_pacing import FramePacer
from bookledger.ui.dpg_window import (
    USER,
    client_resize,
    client_size,
    own_window,
    work_area,
)
from bookledger.resources import resource_path
from bookledger.ui.catalog_text import catalog_display_title, truncate_to_two_lines
from bookledger.ui.genre_colors import genre_label_colors

CARD_WIDTH, CARD_HEIGHT, GAP = 190, 405, 12
PREVIEW = (166, 249)
BUFFER_ROWS = 1
TEXTURE_LIMIT = 64
WORKERS = 2
TITLE = "BookLedger - Book collection manager"


def rgb(value):
    return tuple(int(value.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)) + (255,)


PAGE = rgb("#17212b")
SURFACE = rgb("#213142")
BORDER = rgb("#385366")
PREVIEW_BG = rgb("#152432")
TEXT = rgb("#f4f7fb")
MUTED = rgb("#bfd0df")
TEAL = rgb("#087f7b")
SIDEBAR = rgb("#0b2e40")


def photo_key(row, data_dir):
    # Never resolve a corrupted photo reference outside the portable library.
    data_dir = Path(data_dir).resolve()
    sold = row.get("status") == "Sold"
    try:
        path = (data_dir / row["photo_path"]).resolve()
        path.relative_to(data_dir)
        stat = path.stat()
        revision = (stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    except (OSError, ValueError, TypeError, KeyError):
        return data_dir, None, sold
    return path, revision, sold


def decode_cover(key):
    path, revision, sold = key
    if revision is None:
        return None
    try:
        with Image.open(path) as source:
            image = ImageOps.fit(
                source.convert("RGB"), PREVIEW, method=Image.Resampling.LANCZOS
            )
        if sold:
            image = Image.blend(image, Image.new("RGB", PREVIEW, "#9ca3af"), 0.48)
        # Static textures require contiguous normalized RGBA floats. Pillow
        # performs channel conversion in native code; extended slices interleave
        # them without a Python iteration per pixel.
        pixels = array("f", [0.0]) * (PREVIEW[0] * PREVIEW[1] * 4)
        for index, channel in enumerate(image.convert("RGBA").split()):
            values = array("f")
            values.frombytes(
                channel.convert("F").point(lambda value: value / 255).tobytes()
            )
            pixels[index::4] = values
        return pixels
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


@dataclass
class Card:
    node: int
    image: int
    placeholder: int
    key: tuple
    position: tuple
    row: dict
    loaded: bool = False


class Catalog:
    def __init__(self, catalog, data_dir, appearance="Dark"):
        self.catalog = catalog
        self.data_dir = Path(data_dir).resolve()
        global PAGE, SURFACE, BORDER, PREVIEW_BG, TEXT, MUTED
        self.appearance = appearance
        if appearance == "Light":
            PAGE, SURFACE, BORDER, PREVIEW_BG, TEXT, MUTED = map(
                rgb, ("#edf2f6", "#ffffff", "#b6c7d3", "#dce5eb", "#17212b", "#435568")
            )
        else:
            PAGE, SURFACE, BORDER, PREVIEW_BG, TEXT, MUTED = map(
                rgb, ("#17212b", "#213142", "#385366", "#152432", "#f4f7fb", "#bfd0df")
            )
        self.rows = []
        self.cards = {}
        self.cache = OrderedDict()
        self.jobs = {}
        self.executor = ThreadPoolExecutor(
            max_workers=WORKERS, thread_name_prefix="PrototypeCover"
        )
        self.visible = []
        self.visual_key = None
        self.scroll = 0
        self.maximum = 0
        self.columns = 1
        self.descending = False
        self.layout_dirty = True
        self.layout_size = None
        self.drawlist_size = None
        self.pacer = None
        self.realized_grid_size = None
        self.was_minimized = False
        self.max_cards = 0
        self.max_textures = 0
        self.dragging = False
        self.title_cache = {}
        dpg.create_context()
        dpg.configure_app(manual_callback_management=True)
        self._theme()
        fonts = Path("C:/Windows/Fonts")
        with dpg.font_registry():
            self.font = dpg.add_font(str(fonts / "segoeui.ttf"), 17)
            self.title_font = dpg.add_font(str(fonts / "segoeuib.ttf"), 20)
            self.author_font = dpg.add_font(str(fonts / "segoeui.ttf"), 16)
            self.small_font = dpg.add_font(str(fonts / "segoeui.ttf"), 14)
            self.genre_font = dpg.add_font(str(fonts / "segoeuib.ttf"), 14)
            self.heading_font = dpg.add_font(str(fonts / "segoeuib.ttf"), 36)
        dpg.bind_font(self.font)
        with dpg.texture_registry(show=False, tag="textures"):
            self.blank = dpg.add_static_texture(1, 1, (0, 0, 0, 0))
        with dpg.window(
            tag="main",
            no_title_bar=True,
            no_resize=True,
            no_move=True,
            no_collapse=True,
            no_scrollbar=True,
            no_scroll_with_mouse=True,
        ):
            dpg.add_drawlist(210, 850, pos=(0, 0), tag="sidebar")
            dpg.add_text("Catalog", pos=(275, 26), color=TEXT, tag="heading")
            dpg.bind_item_font("heading", self.heading_font)
            dpg.add_text(
                "Your collection", pos=(230, 83), color=TEXT, tag="catalog-subtitle"
            )
            dpg.add_input_text(
                tag="search",
                hint="Search books (title, author, ID) ...",
                callback=self._query,
                width=228,
                pos=(1030, 23),
            )
            dpg.add_button(
                label="Refresh",
                tag="refresh",
                pos=(1164, 74),
                width=94,
                callback=self._refresh,
            )
            fields = self.catalog.list_copies()
            names = {
                key: ["All", *sorted({row[key] for row in fields if row[key]})]
                for key in ("genre", "condition", "location", "status")
            }
            for key in names:
                dpg.add_text(key.title(), tag=f"{key}-label")
                dpg.add_combo(
                    names[key], tag=key, default_value="All", callback=self._query
                )
            dpg.add_button(label="Clear", tag="clear", callback=self._clear)
            dpg.add_text("Sort by", tag="sort-label")
            dpg.add_combo(
                [
                    "Title",
                    "Copy ID",
                    "Price",
                    "Genre",
                    "Condition",
                    "Location",
                    "Status",
                ],
                tag="sort",
                default_value="Title",
                callback=self._query,
            )
            dpg.add_button(label="↑", tag="direction", callback=self._toggle)
            with dpg.child_window(
                tag="grid", pos=(228, 195), width=1034, height=608, border=False
            ):
                dpg.add_drawlist(1026, 1, tag="cards")
            dpg.add_text("0 physical copy/copies shown", tag="count", color=MUTED)
            dpg.add_text("", tag="version-label", color=MUTED)
        left, top, right, bottom = work_area()
        width = max(1000, min(1280, right - left - 20))
        height = max(650, min(850, bottom - top - 45))
        icon = str(resource_path("assets", "icon.ico"))
        dpg.create_viewport(
            title=TITLE,
            small_icon=icon,
            large_icon=icon,
            width=width,
            height=height,
            x_pos=left,
            y_pos=top,
            min_width=1000,
            min_height=650,
            max_width=2560,
            max_height=1440,
            vsync=True,
            clear_color=PAGE,
        )
        dpg.setup_dearpygui()
        dpg.set_primary_window("main", True)
        # Promoting a primary window resets its ImGui window flags. Restore the
        # fixed, non-scrollable shell; wheel input belongs to its child panels.
        dpg.configure_item(
            "main", no_move=True, no_scrollbar=True, no_scroll_with_mouse=True
        )
        dpg.show_viewport()
        dpg.render_dearpygui_frame()
        self.hwnd = own_window(TITLE)
        self.pacer = FramePacer(self.hwnd)
        client_resize(self.hwnd, width, height)
        self.pump()

    def _theme(self):
        with dpg.theme() as theme:
            with dpg.theme_component(dpg.mvAll):
                for name, value in (
                    ("WindowBg", PAGE),
                    ("ChildBg", PAGE),
                    ("PopupBg", SURFACE),
                    ("ModalWindowDimBg", (20, 22, 26, 165)),
                    ("Text", TEXT),
                    ("TextDisabled", MUTED),
                    ("Border", BORDER),
                    ("FrameBg", SURFACE),
                    ("FrameBgHovered", rgb("#31485b")),
                    (
                        "Button",
                        rgb("#30485b") if self.appearance == "Dark" else rgb("#e3edf4"),
                    ),
                    ("ButtonHovered", TEAL),
                    ("ButtonActive", TEAL),
                    (
                        "Header",
                        rgb("#1a4651") if self.appearance == "Dark" else rgb("#cde2e7"),
                    ),
                    (
                        "HeaderHovered",
                        rgb("#245765") if self.appearance == "Dark" else rgb("#c0dade"),
                    ),
                    (
                        "HeaderActive",
                        rgb("#1a4651") if self.appearance == "Dark" else rgb("#cde2e7"),
                    ),
                    (
                        "TableHeaderBg",
                        SIDEBAR if self.appearance == "Dark" else rgb("#d8e5ee"),
                    ),
                    ("TableRowBg", SURFACE),
                    ("TableRowBgAlt", SURFACE),
                    ("Tab", SURFACE),
                    ("TabHovered", TEAL),
                    ("TabSelected", TEAL),
                    ("TabDimmedSelected", TEAL),
                    ("TitleBg", SURFACE),
                    ("TitleBgActive", TEAL),
                    ("CheckMark", TEAL),
                    ("ScrollbarBg", PAGE),
                    ("ScrollbarGrab", rgb("#bfc6ca")),
                    ("ScrollbarGrabHovered", rgb("#d1d9df")),
                    ("ScrollbarGrabActive", rgb("#dde5eb")),
                ):
                    dpg.add_theme_color(getattr(dpg, "mvThemeCol_" + name), value)
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
                dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 6, 4)
                dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 6, 5)
                dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 4)
                dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1)
                dpg.add_theme_style(dpg.mvStyleVar_ScrollbarSize, 10)
                dpg.add_theme_style(dpg.mvStyleVar_CellPadding, 8, 3)
                dpg.add_theme_style(dpg.mvStyleVar_ScrollbarRounding, 0)
                dpg.add_theme_style(dpg.mvStyleVar_GrabMinSize, 10)
            with dpg.theme_component(dpg.mvButton, enabled_state=False):
                dpg.add_theme_color(dpg.mvThemeCol_Button, PAGE)
                dpg.add_theme_color(dpg.mvThemeCol_Text, MUTED)
                dpg.add_theme_color(dpg.mvThemeCol_Border, BORDER)
        previous = getattr(self, "_bound_theme", None)
        self._bound_theme = theme
        dpg.bind_theme(theme)
        if previous is not None:
            dpg.delete_item(previous)

    def _shell_layout(self):
        width, height = client_size(self.hwnd)
        if (width, height) == self.layout_size:
            return
        self.layout_size = (width, height)
        body = max(420, width - 246)
        dpg.configure_item("grid", width=body, height=max(180, height - 242))
        dpg.configure_item("sidebar", height=height)
        dpg.delete_item("sidebar", children_only=True)
        dpg.draw_rectangle(
            (0, 0), (210, height), fill=SIDEBAR, color=SIDEBAR, parent="sidebar"
        )
        dpg.draw_text(
            (15, 24), "BookLedger", size=22, color=rgb("#f4f7fb"), parent="sidebar"
        )
        dpg.draw_rectangle(
            (12, 133), (198, 179), fill=TEAL, color=TEAL, parent="sidebar", rounding=3
        )
        dpg.draw_text(
            (63, 148), "Catalog", size=16, color=rgb("#f4f7fb"), parent="sidebar"
        )
        dpg.configure_item("search", pos=(width - 252, 23))
        dpg.configure_item("refresh", pos=(width - 116, 74))
        weights = (0.22, 0.18, 0.19, 0.16)
        x = 240
        available = max(250, body - 200)
        for key, weight in zip(("genre", "condition", "location", "status"), weights):
            size = max(62, round(available * weight / 0.75))
            dpg.configure_item(f"{key}-label", pos=(x, 128))
            dpg.configure_item(key, pos=(x, 145), width=size - 8)
            x += size
        dpg.configure_item("clear", pos=(x, 145), width=45)
        dpg.configure_item("sort-label", pos=(x + 52, 128))
        dpg.configure_item("sort", pos=(x + 52, 145), width=max(45, width - x - 126))
        dpg.configure_item("direction", pos=(width - 68, 145), width=42)
        dpg.configure_item("count", pos=(230, height - 31))
        dpg.configure_item("version-label", pos=(width - 180, height - 31))
        self.layout_dirty = True

    def _query(self, *_args):
        self.rows = self.catalog.list_copies(
            search=dpg.get_value("search"),
            genre=dpg.get_value("genre"),
            condition=dpg.get_value("condition"),
            location=dpg.get_value("location"),
            status=dpg.get_value("status"),
        )
        sort_key = {
            "Title": lambda row: row["title"].casefold(),
            "Copy ID": lambda row: row["copy_id"],
            "Price": lambda row: row["display_price_minor"],
        }[dpg.get_value("sort")]
        self.rows.sort(
            key=lambda row: (sort_key(row), row["copy_id"]), reverse=self.descending
        )
        dpg.set_value("count", f"{len(self.rows)} physical copy/copies shown")
        self.layout_dirty = True

    def _clear(self, *_args):
        for key in ("genre", "condition", "location", "status"):
            dpg.set_value(key, "All")
        dpg.set_value("search", "")
        self._query()

    def _toggle(self, *_args):
        self.descending = not self.descending
        dpg.configure_item("direction", label="↓" if self.descending else "↑")
        self._query()

    def _refresh(self, *_args):
        for copy_id in tuple(self.cards):
            self._remove(copy_id)
        self._query()
        dpg.set_y_scroll("grid", 0)

    def _measure(self, text, font):
        return dpg.get_text_size(text, font=font)[0]

    def _make_card(self, row, x, y):
        node = dpg.add_draw_node(parent="cards")
        dpg.apply_transform(node, dpg.create_translation_matrix([x, y, 0]))
        dpg.draw_rectangle(
            (0, 0),
            (CARD_WIDTH, CARD_HEIGHT),
            fill=SURFACE,
            color=BORDER,
            rounding=7,
            parent=node,
        )
        dpg.draw_rectangle(
            (12, 12), (178, 261), fill=PREVIEW_BG, color=PREVIEW_BG, parent=node
        )
        placeholder = dpg.draw_text(
            (38, 130), "Loading photo…", size=12, color=MUTED, parent=node
        )
        cover = dpg.draw_image(
            self.blank, (12, 12), (178, 261), show=False, parent=node
        )
        if row["status"] == "Sold":
            dpg.draw_rectangle(
                (63, 121),
                (127, 154),
                fill=rgb("#b42318"),
                color=rgb("#b42318"),
                parent=node,
            )
            sold = dpg.draw_text(
                (72, 125), "SOLD", size=20, color=(255, 255, 255, 255), parent=node
            )
            dpg.bind_item_font(sold, self.title_font)
        elif row["status"] == "Not for Sale":
            dpg.draw_circle(
                (158, 34),
                15,
                fill=rgb("#334155"),
                color=(255, 255, 255, 255),
                parent=node,
            )
            dpg.draw_rectangle(
                (150, 33),
                (166, 43),
                fill=(255, 255, 255, 255),
                color=(255, 255, 255, 255),
                rounding=2,
                parent=node,
            )
            dpg.draw_polyline(
                [(152, 33), (152, 28), (155, 25), (161, 25), (164, 28), (164, 33)],
                color=(255, 255, 255, 255),
                thickness=2,
                parent=node,
            )
            dpg.draw_circle(
                (158, 38), 2, fill=rgb("#334155"), color=rgb("#334155"), parent=node
            )
        title = catalog_display_title(row["title"], row.get("subtitle"))
        texts = (title, row["author"], row["genre"] or "Uncategorized")
        if texts not in self.title_cache:
            self.title_cache[texts] = tuple(
                truncate_to_two_lines(
                    text, width, lambda s, f=font: self._measure(s, f)
                )
                for text, width, font in zip(
                    texts,
                    (162, 162, 148),
                    (self.title_font, self.author_font, self.genre_font),
                )
            )
        title, author, genre = self.title_cache[texts]
        # Reserve every line slot, independent of the text's actual shape.
        # Separate footer rows preserve both values even with a wide copy code.
        for value, font, size, color, label_y in (
            (title, self.title_font, 20, getattr(self, "card_title_color", TEXT), 269),
            (author, self.author_font, 16, MUTED, 309),
        ):
            label_x = (
                (CARD_WIDTH - self._measure(value, font)) / 2
                if "\n" not in value
                else 14
            )
            label = dpg.draw_text(
                (max(14, label_x), label_y), value, size=size, color=color, parent=node
            )
            dpg.bind_item_font(label, font)
        bg, fg = genre_label_colors(
            row["genre"],
            "bootstrap-dark" if self.appearance == "Dark" else "bootstrap-light",
        )
        badge_width = (
            max(self._measure(line, self.genre_font) for line in genre.splitlines())
            + 14
        )
        badge_height = 22 + 12 * genre.count("\n")
        dpg.draw_rectangle(
            (12, 344),
            (12 + badge_width, 344 + badge_height),
            fill=rgb(bg),
            color=rgb(bg),
            rounding=5,
            parent=node,
        )
        badge = dpg.draw_text((19, 347), genre, size=14, color=rgb(fg), parent=node)
        dpg.bind_item_font(badge, self.genre_font)
        ordinal = f"Copy {row['display_copy_number']} of {row['display_copy_count']}"
        code = truncate_to_two_lines(
            row["copy_code"], 162, lambda value: self._measure(value, self.small_font)
        )
        ordinal_id = dpg.draw_text(
            (14, 382), ordinal, size=14, color=MUTED, parent=node
        )
        dpg.bind_item_font(ordinal_id, self.small_font)
        for index, line in enumerate(code.splitlines()):
            code_id = dpg.draw_text(
                (176 - self._measure(line, self.small_font), 382 + index * 14),
                line,
                size=14,
                color=MUTED,
                parent=node,
            )
            dpg.bind_item_font(code_id, self.small_font)
        self.cards[row["copy_id"]] = Card(
            node, cover, placeholder, photo_key(row, self.data_dir), (x, y), row
        )

    def _remove(self, copy_id):
        card = self.cards.pop(copy_id)
        dpg.delete_item(card.node)

    def _layout(self):
        width, height = dpg.get_item_rect_size("grid")
        if width <= 1 or height <= 1:
            return
        self.realized_grid_size = (width, height)
        width = max(1, width - 10)
        columns = max(1, width // (CARD_WIDTH + GAP))
        row_height = CARD_HEIGHT + GAP
        total_rows = math.ceil(len(self.rows) / columns)
        extent = max(1, total_rows * row_height)
        size = (width, extent)
        if size != self.drawlist_size:
            self.drawlist_size = size
            dpg.configure_item("cards", width=width, height=extent)
        self.scroll = dpg.get_y_scroll("grid")
        top = max(0, min(self.scroll, max(0, extent - height)))
        self.maximum = max(0, extent - height)
        self.columns = columns
        first = min(total_rows, int(top // row_height))
        last = min(total_rows, math.ceil((top + height) / row_height))
        start = max(0, first - BUFFER_ROWS) * columns
        end = min(total_rows, last + BUFFER_ROWS) * columns
        self.visible = [
            row["copy_id"] for row in self.rows[first * columns : last * columns]
        ]
        buffered = list(enumerate(self.rows[start:end], start=start))
        if len(buffered) > TEXTURE_LIMIT:
            visible = set(self.visible)
            buffered = sorted(
                buffered, key=lambda pair: pair[1]["copy_id"] not in visible
            )[:TEXTURE_LIMIT]
        desired = {row["copy_id"] for _, row in buffered}
        for copy_id in tuple(self.cards):
            if copy_id not in desired:
                self._remove(copy_id)
        for index, row in buffered:
            line, col = divmod(index, columns)
            x, y = col * (CARD_WIDTH + GAP) + GAP // 2, line * row_height + GAP // 2
            card = self.cards.get(row["copy_id"])
            if card is not None and card.row != row:
                self._remove(row["copy_id"])
                card = None
            if card is None:
                self._make_card(row, x, y)
            elif card.position != (x, y):
                dpg.apply_transform(card.node, dpg.create_translation_matrix([x, y, 0]))
                card.position = (x, y)
        self.visual_key = (columns, first, last, len(self.rows))
        self.layout_dirty = False
        self.max_cards = max(self.max_cards, len(self.cards))

    def _show_cover(self, card, texture):
        if texture is None:
            dpg.configure_item(card.placeholder, text="Photo Unavailable")
        else:
            dpg.configure_item(card.image, texture_tag=texture, show=True)
            dpg.hide_item(card.placeholder)
        card.loaded = True

    def _cached_texture(self, key, pixels):
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        pinned = {card.key for card in self.cards.values() if card.loaded}
        if len(self.cache) >= TEXTURE_LIMIT:
            old = next(
                (candidate for candidate in self.cache if candidate not in pinned), None
            )
            if old is None:
                return None
            dpg.delete_item(self.cache.pop(old))
        texture = dpg.add_static_texture(*PREVIEW, pixels, parent="textures")
        self.cache[key] = texture
        self.max_textures = max(self.max_textures, len(self.cache))
        return texture

    def _load_covers(self):
        completed = {}
        for key, future in tuple(self.jobs.items()):
            if future.done():
                del self.jobs[key]
                completed[key] = future.result()
        order = self.visible + [key for key in self.cards if key not in self.visible]
        for copy_id in order:
            card = self.cards.get(copy_id)
            if card is None or card.loaded:
                continue
            key = card.key
            if key in self.cache:
                self.cache.move_to_end(key)
                self._show_cover(card, self.cache[key])
            elif key in completed:
                pixels = completed[key]
                if pixels is None:
                    self._show_cover(card, None)
                else:
                    texture = self._cached_texture(key, pixels)
                    if texture is not None:
                        self._show_cover(card, texture)
            elif key[1] is None:
                self._show_cover(card, None)
            elif key not in self.jobs and len(self.jobs) < WORKERS:
                future = self.executor.submit(decode_cover, key)
                self.jobs[key] = future
                if self.pacer:
                    future.add_done_callback(lambda _future: self.pacer.signal())

    def _needs_layout(self):
        if self.layout_dirty or abs(dpg.get_y_scroll("grid") - self.scroll) > 0.1:
            return True
        return (
            self.pacer is not None
            and tuple(dpg.get_item_rect_size("grid")) != self.realized_grid_size
        )

    def frame(self):
        if self.pacer:
            self.pacer.wait(
                active=self._needs_layout() or bool(self.jobs) or self.dragging
            )
        jobs = dpg.get_callback_queue()
        if jobs:
            dpg.run_callbacks(jobs)
        minimized = bool(self.pacer and USER.IsIconic(self.hwnd))
        if not minimized:
            if self.was_minimized:
                self.layout_dirty = True
            self._shell_layout()
            if self._needs_layout():
                self._layout()
        self.was_minimized = minimized
        self._load_covers()
        dpg.render_dearpygui_frame()

    def pump(self):
        self.frame()
        self.frame()

    def wait_layout(self):
        limit = time.perf_counter() + 10
        while self._needs_layout():
            self.frame()
            assert time.perf_counter() < limit, (dpg.get_y_scroll("grid"), self.scroll)

    def wait_covers(self):
        limit = time.perf_counter() + 10
        while True:
            self.frame()
            if not self._needs_layout() and all(
                identity in self.cards and self.cards[identity].loaded
                for identity in self.visible
            ):
                return
            assert time.perf_counter() < limit, "Visible covers failed to settle"

    def close(self):
        self.executor.shutdown(wait=True, cancel_futures=True)
        if self.pacer:
            self.pacer.close()
        dpg.destroy_context()
