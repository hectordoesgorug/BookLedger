"""Shared native page layout helpers."""

import tkinter as tk
from tkinter import ttk


def titled_panel(parent, title, *, padding=12):
    """Rounded panel with an internal title and an independent content frame."""
    panel = ttk.Frame(parent, style="LibraryPanel.TFrame", padding=padding)
    ttk.Label(panel, text=title, style="Dialog.TLabel").pack(anchor="w", pady=(0, 8))
    content = ttk.Frame(panel, style="Card.TFrame")
    content.pack(fill="both", expand=True)
    return panel, content


def wrapping_label(parent, **options):
    label = ttk.Label(parent, width=1, wraplength=250, justify="left", **options)
    def fit(event):
        width = max(1, event.width - 4)
        if int(label.cget("wraplength")) != width:
            label.configure(wraplength=width)
    label.bind("<Configure>", fit, add="+")
    return label


def section(parent, title, *, last=False):
    panel = ttk.Frame(parent, style="LibraryPanel.TFrame", padding=(12, 6))
    panel.pack(fill="x", pady=(0, 0 if last else 8))
    ttk.Label(panel, text=title, style="DashboardHeading.TLabel").pack(anchor="w", pady=(0, 4))
    content = ttk.Frame(panel, style="Card.TFrame")
    content.pack(fill="x")
    return content


def metric(parent, label, value, style, *, label_style="Card.TLabel"):
    card = ttk.Frame(parent, style=style, padding=(10, 4))
    ttk.Label(card, text=label, style=label_style).pack(anchor="w")
    ttk.Label(card, text=str(value), style="Metric.TLabel").pack(anchor="w")
    return card


def responsive_row(parent, widgets, choices, minimum=0, *, expand=True):
    """Choose the widest arrangement that fits the measured widgets."""
    cell = max(minimum, *(widget.winfo_reqwidth() for widget in widgets)) + 8
    previous = 0

    def arrange(width):
        nonlocal previous
        columns = next((n for n in choices if cell * n <= width), choices[-1])
        if columns == previous:
            return
        for index in range(max(columns, previous)):
            parent.columnconfigure(index, weight=int(index < columns),
                                   uniform="equal" if index < columns else "")
        for index, widget in enumerate(widgets):
            row, column = divmod(index, columns)
            widget.grid(row=row, column=column, sticky="nsew" if expand else "n",
                        padx=4, pady=(8 if row else 0, 0))
        previous = columns

    parent.bind("<Configure>", lambda event: arrange(event.width))
    arrange(parent.winfo_width())


def scrolling_body(parent, router=None, *, fit_width=True, fill_height=False):
    """Keep the viewport bounded while allowing tall sections to request their full height."""
    canvas = tk.Canvas(parent, highlightthickness=0, takefocus=True,
                       background=ttk.Style(parent).lookup("Workspace.TFrame", "background"))
    vertical = ttk.Scrollbar(parent, command=canvas.yview)
    vertical.pack(side="right", fill="y")
    canvas.configure(yscrollcommand=vertical.set)
    horizontal = ttk.Scrollbar(parent, orient="horizontal", command=canvas.xview)
    canvas.configure(xscrollcommand=horizontal.set)
    canvas.pack(fill="both", expand=True)
    body = ttk.Frame(canvas, style="Workspace.TFrame")
    window = canvas.create_window(0, 0, anchor="nw", window=body)

    def resize(_event):
        width = canvas.winfo_width()
        needed = width if fit_width else max(width, body.winfo_reqwidth())
        if fill_height:
            body.rowconfigure(0, minsize=canvas.winfo_height())
        canvas.itemconfigure(window, width=needed)
        canvas.configure(scrollregion=canvas.bbox(window))
        if needed > width and not horizontal.winfo_manager():
            horizontal.pack(side="bottom", fill="x", before=canvas)
        elif needed == width and horizontal.winfo_manager():
            horizontal.pack_forget()

    canvas.bind("<<ThemeChanged>>", lambda _: canvas.configure(
        background=ttk.Style(parent).lookup("Workspace.TFrame", "background")))
    canvas.bind("<Configure>", resize)
    body.bind("<Configure>", resize)
    if router is not None:
        router.register(canvas, canvas)
    canvas.bind("<Prior>", lambda _event: canvas.yview_scroll(-1, "pages"))
    canvas.bind("<Next>", lambda _event: canvas.yview_scroll(1, "pages"))
    # Tab traversal can move into a clipped part of the embedded frame.
    def reveal(event):
        widget = event.widget
        if not str(widget).startswith(f"{body}."):
            return
        for start, extent, viewport, total, offset, move in (
            (widget.winfo_rooty() - body.winfo_rooty(), widget.winfo_height(),
             canvas.winfo_height(), body.winfo_height(), canvas.canvasy(0), canvas.yview_moveto),
            (widget.winfo_rootx() - body.winfo_rootx(), widget.winfo_width(),
             canvas.winfo_width(), body.winfo_width(), canvas.canvasx(0), canvas.xview_moveto),
        ):
            if total <= viewport:
                continue
            if start < offset:
                move(start / total)
            elif start + extent > offset + viewport:
                move((start + extent - viewport) / total)

    top = canvas.winfo_toplevel()
    binding = top.bind("<FocusIn>", reveal, add="+")
    canvas.bind("<Destroy>", lambda _event: top.unbind("<FocusIn>", binding), add="+")
    return body
