"""A continuous Catalog grid with a bounded set of native card widgets."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import math
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk


@dataclass
class VisibleCard:
    widget: ttk.Frame
    item: int
    row: dict
    photo_key: tuple
    photo_label: tk.Label | None = None
    loaded: bool = False


class CatalogViewport:
    """Keep one logical scroll extent, realizing only nearby physical copies.

    Tk owns all widgets and images on its event thread. Workers decode Pillow
    pixels only; at most two outstanding loads are submitted by this view.
    """

    BUFFER_ROWS = 1
    WORKERS = 2

    def __init__(self, app, parent):
        self.app = app
        self.canvas = tk.Canvas(parent, highlightthickness=0, background=app._page_bg)
        self.scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.canvas.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.rows = []
        self.cards = {}
        self._pool = []
        self.sizes = None
        self.card_height = 0
        self.columns = 1
        self._visible_ids = []
        self._layout_id = None
        self._poll_id = None
        self._extent = None
        self._closed = False
        self._updating = False
        self._jobs = {}
        self._executor = ThreadPoolExecutor(max_workers=self.WORKERS, thread_name_prefix="CatalogCover")
        self.canvas.configure(yscrollcommand=self._scroll_changed)
        self.canvas.bind("<Configure>", self._schedule)
        self.canvas.bind("<Destroy>", self._on_destroy, add="+")
        router = getattr(app, "_mousewheel_router", None)
        if router is not None:
            router.register(self.canvas, parent)

    @staticmethod
    def column_count(width, card_width, gap):
        return max(1, max(width, 1) // (card_width + gap))

    def _scroll_changed(self, first, last):
        self.scrollbar.set(first, last)
        self._schedule()

    def _schedule(self, _event=None):
        if not self._closed and not self._updating and self._layout_id is None:
            self._layout_id = self.canvas.after_idle(self._layout)

    def set_rows(self, rows):
        """Refresh the result set and retain compatible realized cards."""
        sizes = self.app._catalog_dimensions(self.canvas.winfo_fpixels("1i"))
        unchanged = sizes == self.sizes and len(rows) == len(self.rows) and {
            row["copy_id"]: row for row in rows
        } == {row["copy_id"]: row for row in self.rows}
        self._updating = True
        try:
            old_height = self.card_height
            if not unchanged:
                self.card_height = self.app._measure_catalog_card_height(self.canvas, rows, sizes)
            if sizes != self.sizes:
                for copy_id in tuple(self.cards):
                    self._destroy_card(self.cards.pop(copy_id))
                self._discard_pool()
            self.sizes = sizes
            self.rows = list(rows)
            # Check only realized photos. Offscreen copies are checked when loaded.
            current_rows = {row["copy_id"]: row for row in rows}
            for copy_id, card in tuple(self.cards.items()):
                row = current_rows.get(copy_id)
                if row != card.row or self._photo_key(row) != card.photo_key:
                    self._retire_card(copy_id)
                elif card.loaded and card.photo_label is not None and not getattr(card.photo_label, "_cover", None):
                    # A failed read must be retried on explicit refresh.
                    self._retire_card(copy_id)
                elif self.card_height != old_height:
                    card.widget.configure(height=self.card_height)
                    self.canvas.itemconfigure(card.item, height=self.card_height)
        finally:
            self._updating = False
        self._schedule()

    def _photo_key(self, row):
        return self.app._catalog_thumbnail_key(
            self.app._catalog_photo_path(row), row["status"], self.sizes[2]
        )

    def _layout(self):
        self._layout_id = None
        if self._closed or self._updating or self.sizes is None:
            return
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        if width <= 1 or height <= 1:
            return
        if self.app._catalog_dimensions(self.canvas.winfo_fpixels("1i")) != self.sizes:
            self.set_rows(self.rows)
            return
        card_width, gap, _preview = self.sizes
        cell_width = card_width + gap
        self.columns = self.column_count(width, card_width, gap)
        cell_height = max(1, self.card_height + gap)
        row_count = math.ceil(len(self.rows) / self.columns)
        extent = (0, 0, max(width, self.columns * cell_width), row_count * cell_height)
        if extent != self._extent:
            self._extent = extent
            self.canvas.configure(scrollregion=extent)
        top = max(0, self.canvas.canvasy(0))
        first_row = min(row_count, int(top // cell_height))
        last_row = min(row_count, math.ceil((top + height) / cell_height))
        visible = self.rows[first_row * self.columns:last_row * self.columns]
        buffered = self.rows[
            max(0, first_row - self.BUFFER_ROWS) * self.columns:
            min(row_count, last_row + self.BUFFER_ROWS) * self.columns
        ]
        self._visible_ids = [row["copy_id"] for row in visible]
        desired = {row["copy_id"] for row in buffered}
        for copy_id in tuple(self.cards):
            if copy_id not in desired:
                self._retire_card(copy_id)

        missing = [row for row in buffered if row["copy_id"] not in self.cards]
        reuse_count = min(len(missing), len(self._pool))
        for row in missing[:reuse_count]:
            card = self._pool.pop()
            self.app._rebind_catalog_card(card.widget, row, self.sizes)
            card.row = row
            card.photo_key = self._photo_key(row)
            card.loaded = False
            card.widget.configure(height=self.card_height)
            self.canvas.itemconfigure(card.item, height=self.card_height)
            self.cards[row["copy_id"]] = card
        missing = missing[reuse_count:]
        if missing:
            widgets, _images = self.app._build_copy_cards(
                self.canvas, missing, self.sizes, height=self.card_height,
                thumbnail_loader=self._make_placeholder,
            )
            for row, widget in zip(missing, widgets, strict=True):
                key = self._photo_key(row)
                item = self.canvas.create_window(0, 0, anchor="nw", window=widget,
                                                 width=card_width, height=self.card_height)
                self.cards[row["copy_id"]] = VisibleCard(
                    widget, item, row, key, widget.winfo_children()[0]._catalog_photo_label,
                )
        self._discard_pool()
        start = max(0, first_row - self.BUFFER_ROWS) * self.columns
        for index, row in enumerate(buffered, start=start):
            card = self.cards[row["copy_id"]]
            line, column = divmod(index, self.columns)
            position = (column * cell_width + gap // 2, line * cell_height + gap // 2)
            if list(position) != self.canvas.coords(card.item):
                self.canvas.coords(card.item, *position)
            if self.canvas.itemcget(card.item, "state") == "hidden":
                self.canvas.itemconfigure(card.item, state="normal")
        self._load_covers()

    def _make_placeholder(self, art, _row, _preview):
        label = tk.Label(art, text="Loading photo…", background=self.app._preview,
                         foreground=self.app._muted, bd=0, padx=0, pady=0, highlightthickness=0)
        label.place(relx=.5, rely=.5, anchor="center")
        art._catalog_photo_label = label

    def _retire_card(self, copy_id):
        card = self.cards.pop(copy_id)
        self.canvas.itemconfigure(card.item, state="hidden")
        self._pool.append(card)

    def _destroy_card(self, card):
        self.canvas.delete(card.item)
        card.widget.destroy()

    def _discard_pool(self):
        for card in self._pool:
            self._destroy_card(card)
        self._pool.clear()

    def _show_image(self, card, image):
        label = card.photo_label
        if image is None:
            label.configure(text="Photo Unavailable")
        else:
            label._cover = ImageTk.PhotoImage(image, master=label)
            label.configure(image=label._cover, text="")
            label.place(x=0, y=0, relx=0, rely=0, anchor="nw")
        card.loaded = True

    def _load_covers(self):
        # Collect completed loads before scheduling new work. Results from
        # cards scrolled out of view may warm the bounded cache but never a widget.
        completed = {}
        for key, future in tuple(self._jobs.items()):
            if not future.done():
                continue
            del self._jobs[key]
            try:
                image = future.result()
            except (OSError, ValueError, Image.DecompressionBombError):
                image = None
            if image is not None:
                self.app._remember_catalog_thumbnail(key, image)
            completed[key] = image

        # Prioritize onscreen covers over the prefetch buffer.
        order = self._visible_ids + [key for key in self.cards if key not in self._visible_ids]
        for copy_id in order:
            card = self.cards.get(copy_id)
            if card is None or card.loaded:
                continue
            key = card.photo_key
            if key in completed and self._photo_key(card.row) != key:
                card.photo_key = self._photo_key(card.row)
                key = card.photo_key
            image = self.app._catalog_cached_pixels(key)
            if image is not None:
                self._show_image(card, image)
            elif key in completed:
                self._show_image(card, completed[key])
            elif key[1] is None:
                self._show_image(card, None)
            elif key not in self._jobs and len(self._jobs) < self.WORKERS:
                path, _revision, size, sold = key
                self._jobs[key] = self._executor.submit(
                    self.app._load_catalog_thumbnail, path, "Sold" if sold else "Available", size
                )
        if self._jobs and self._poll_id is None:
            self._poll_id = self.canvas.after(12, self._poll)

    def _poll(self):
        self._poll_id = None
        if not self._closed:
            self._load_covers()

    def visible_ready(self):
        return self._layout_id is None and (not self.rows or bool(self._visible_ids)) and all(
            copy_id in self.cards and self.cards[copy_id].loaded for copy_id in self._visible_ids
        )

    def _on_destroy(self, event):
        if event.widget is self.canvas:
            self.close()

    def close(self):
        if self._closed:
            return
        self._closed = True
        for callback in (self._layout_id, self._poll_id):
            if callback is not None:
                try:
                    self.canvas.after_cancel(callback)
                except tk.TclError:
                    pass
        self._executor.shutdown(wait=False, cancel_futures=True)
        self._jobs.clear()
        self.cards.clear()
        self._pool.clear()
        self.rows.clear()
        self._visible_ids.clear()
