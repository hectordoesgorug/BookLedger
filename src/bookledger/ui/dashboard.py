"""Dashboard layout. All sections share one vertically scrolling workspace."""

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


def _action_icon(master, name, color, size):
    image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(image)
    if name == "add":
        draw.line((32, 6, 32, 58), color, 6)
        draw.line((6, 32, 58, 32), color, 6)
    elif name == "catalog":
        for side in (-1, 1):
            draw.line([(32, 14), (32 + side * 11, 9), (32 + side * 27, 9),
                       (32 + side * 27, 50), (32 + side * 11, 50), (32, 55), (32, 14)],
                      color, 5, joint="curve")
    elif name == "folder":
        draw.line([(5, 53), (5, 10), (24, 10), (31, 18), (59, 18), (59, 53), (5, 53)],
                  color, 5, joint="curve")
    else:
        draw.ellipse((9, 5, 55, 23), outline=color, width=5)
        for x in (11, 53):
            draw.line((x, 14, x, 49), color, 5)
        for y in (32, 49):
            draw.arc((9, y - 9, 55, y + 9), 0, 180, fill=color, width=5)
    return ImageTk.PhotoImage(image.resize((size, size), Image.Resampling.LANCZOS), master=master)


def _section(parent, title, *, last=False):
    panel = ttk.Frame(parent, style="LibraryPanel.TFrame", padding=(12, 6))
    panel.pack(fill="x", pady=(0, 0 if last else 8))
    ttk.Label(panel, text=title, style="DashboardHeading.TLabel").pack(anchor="w", pady=(0, 4))
    content = ttk.Frame(panel, style="Card.TFrame")
    content.pack(fill="x")
    return content


def _metric(parent, label, value, style):
    card = ttk.Frame(parent, style=style, padding=(10, 4))
    ttk.Label(card, text=label, style="Card.TLabel").pack(anchor="w")
    ttk.Label(card, text=str(value), style="Metric.TLabel").pack(anchor="w")
    return card


def _responsive_row(parent, widgets, choices, minimum=0, *, expand=True):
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


def build_dashboard(app):
    canvas = tk.Canvas(app.workspace, background=app._page_bg, highlightthickness=0, takefocus=True)
    scrollbar = ttk.Scrollbar(app.workspace, orient="vertical", command=canvas.yview)
    scrollbar.pack(side="right", fill="y")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(fill="both", expand=True)
    body = ttk.Frame(canvas, style="Workspace.TFrame")
    window = canvas.create_window(0, 0, anchor="nw", window=body)
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
    body.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox(window)))
    app._mousewheel_router.register(canvas, canvas)
    canvas.bind("<Prior>", lambda _event: canvas.yview_scroll(-1, "pages"))
    canvas.bind("<Next>", lambda _event: canvas.yview_scroll(1, "pages"))
    canvas.bind("<Home>", lambda _event: canvas.yview_moveto(0))
    canvas.bind("<End>", lambda _event: canvas.yview_moveto(1))

    counts = app.catalog.counts()
    rows, month, year = app.catalog.dashboard_additions()
    dpi = canvas.winfo_fpixels("1i")
    metrics = ttk.Frame(body, style="Workspace.TFrame")
    metrics.pack(fill="x", pady=(0, 8))
    cards = [
        _metric(metrics, label, counts.get(key, 0), "LibraryPanel.TFrame")
        for label, key in (("Total Copies", "Total copies"), ("Distinct Titles", "Distinct Titles"),
                           ("Available", "Available"), ("Listed", "Listed"),
                           ("Not for Sale", "Not for Sale"), ("Sold", "Sold"))
    ]

    actions = _section(body, "Quick actions")
    buttons = []
    app._dashboard_icons = []
    for icon, text, command in (
        ("add", "Add a Book", app.open_add_form),
        ("catalog", "Open Catalog", lambda: app.show_page("Catalog")),
        ("folder", "Open Poster Folder", app._open_poster_folder),
        ("backup", "Back Up Now", app.create_backup),
    ):
        primary = icon == "add"
        style = "Intake.LibraryPrimary.TButton" if primary else "Dashboard.TButton"
        color = "white" if primary else app.theme_style.lookup("Metric.TLabel", "foreground")
        image = _action_icon(actions, icon, color, round(18 * dpi / 96))
        make_button = app._catalog_action_button if primary else ttk.Button
        button = make_button(actions, text="  " + text, style=style, command=command,
                             image=image, compound="left")
        app._dashboard_icons.append(image)
        button.bind("<FocusIn>", lambda _event: canvas.yview_moveto(0))
        buttons.append(button)

    recent = _section(body, "Recently Added Books")
    sizes = app._catalog_dimensions(dpi)
    gallery, recent.images = app._build_copy_cards(recent, rows, sizes, style="Recent.TFrame")
    if not gallery:
        ttk.Label(recent, text="Add a book to see it here.", style="Detail.TLabel").pack(pady=16)

    summary = _section(body, "Acquisition summary", last=True)
    additions = [_metric(summary, label, value, "Summary.TFrame")
                 for label, value in (("Added this month", month), ("Added this year", year))]
    body.update_idletasks()
    _responsive_row(metrics, cards, (6, 3), minimum=round(128 * dpi / 96))
    _responsive_row(actions, buttons, (4, 2, 1))
    if gallery:
        _responsive_row(recent, gallery, (5, 4, 3, 2, 1), expand=False)
    _responsive_row(summary, additions, (2, 1))
