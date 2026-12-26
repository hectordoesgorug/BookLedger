"""Horizontal physical-copy charts for the Reports workspace."""

import tkinter as tk
from tkinter import font as tkfont, ttk


class BreakdownChart(ttk.Frame):
    def __init__(self, parent, reports):
        super().__init__(parent, style="Card.TFrame")
        self.reports = reports
        self.rows = {}
        self.field = None
        self.heading = ttk.Label(self, style="DashboardHeading.TLabel")
        self.heading.pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(self, highlightthickness=0, width=1, height=190)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", self._draw)
        self.canvas.bind("<<ThemeChanged>>", self._draw)

    def show(self, name):
        self.heading.configure(text=f"Books by {name}")
        self.field = name.lower()
        # The cache belongs to this page only. Reopening Reports reads fresh totals.
        if self.field not in self.rows:
            self.rows[self.field] = self.reports.copy_breakdown(self.field)
        self._draw()

    def _draw(self, _event=None):
        canvas = self.canvas
        width = canvas.winfo_width()
        if not self.field or width < 100:
            return
        style = ttk.Style(self)
        ink = style.lookup("Card.TLabel", "foreground")
        muted = style.lookup("Detail.TLabel", "foreground")
        accent = style.lookup("Metric.TLabel", "foreground")
        canvas.configure(background=style.lookup("Card.TFrame", "background"))
        canvas.delete("all")
        rows = self.rows[self.field]
        font = tkfont.Font(root=canvas, family="Segoe UI", size=10)
        if not rows:
            canvas.configure(height=190)
            canvas.create_text(width / 2, canvas.winfo_height() / 2, text="No inventory data",
                               fill=muted, font=font)
            return

        maximum = rows[0]["copy_count"]
        line = font.metrics("linespace")
        longest = max(font.measure(row[self.field]) for row in rows)
        left = min(longest + 16, width * .45)
        right = width - font.measure(str(maximum)) - 20
        y = 10
        for row in rows:
            label = canvas.create_text(left - 10, y, text=row[self.field], width=left - 12,
                                       justify="right", anchor="ne", fill=ink, font=font)
            bottom = canvas.bbox(label)[3]
            center = (y + bottom) / 2
            count = row["copy_count"]
            end = left + (right - left) * count / maximum
            canvas.create_rectangle(left, center - line / 2, end, center + line / 2, fill=accent, outline="")
            canvas.create_text(end + 6, center, text=str(count), anchor="w", fill=ink, font=font)
            y = bottom + line

        canvas.create_line(left, y, right, y, fill=muted)
        tick_width = font.measure(str(maximum)) + 18
        intervals = max(1, min(6, maximum, int((right - left) / tick_width)))
        for index in range(intervals + 1):
            tick = round(index * maximum / intervals)
            x = left + (right - left) * tick / maximum
            canvas.create_line(x, y, x, y + 4, fill=muted)
            canvas.create_text(x, y + 6, text=str(tick), anchor="n", fill=muted, font=font)
        canvas.create_text((left + right) / 2, y + 2 * line, text="Count",
                           fill=ink, font=("Segoe UI", 10, "bold"))
        # Let the page scrollbar reach the last row without a second wheel region.
        canvas.configure(height=max(190, y + 3 * line))
