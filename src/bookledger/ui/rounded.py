"""Stretchable borders for the library's native ttk widgets."""

from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk


def _tile(master, radius, outside, fill, outline, thickness=1):
    # Tk tiles the interior. A wide center avoids thousands of tiny draws per card.
    size = 2 * radius + 64
    edge = size * 4 - 1
    image = Image.new("RGB", (edge + 1, edge + 1), outside)
    ImageDraw.Draw(image).rounded_rectangle(
        (0, 0, edge, edge), radius=radius * 4, fill=fill, outline=outline, width=thickness * 4
    )
    return ImageTk.PhotoImage(image.resize((size, size), Image.Resampling.LANCZOS), master=master)


def configure_rounded_styles(style, *, page, surface, line, border, accent):
    """Keep the native padding, labels, arrow and editable area inside image borders."""
    scale = style.master.winfo_fpixels("1i") / 96
    # Elements belong to a Tcl theme. Keep their images alive across theme switches.
    if not hasattr(style, "_library_tiles"):
        style._library_tiles = {}
    theme = style.theme_use()

    def install(name, radius, outside, states, children=()):
        radius = round(radius * scale)
        element = f"BookLedger.{name}.{radius}.border"
        key = (theme, element)
        if key not in style._library_tiles:
            images = [_tile(style.master, radius, outside, *colors) for _, colors in states]
            variants = [(state, image) for (state, _), image in zip(states[1:], images[1:])]
            ttk.Style.element_create(style, element, "image", images[0], *variants,
                                     border=radius, padding=0, width=2 * radius + 1, height=2 * radius + 1)
            style._library_tiles[key] = images
        layout = {"sticky": "nswe"}
        if children:
            layout["children"] = children
        ttk.Style.layout(style, name, [(element, layout)])

    for name, radius, outside in (
        ("Settings.TLabelframe", 10, page), ("CatalogCard.TFrame", 8, page), ("LibraryPanel.TFrame", 10, page),
        ("Recent.TFrame", 8, surface), ("Summary.TFrame", 10, surface),
    ):
        ttk.Style.configure(style, name, background=outside, borderwidth=0)
        install(name, radius, outside, [("", (surface, line))])

    for name, outside in (("Dashboard.TButton", surface), ("Library.TButton", page), ("LibraryPrimary.TButton", page),
                          ("Filter.Library.TButton", surface), ("Intake.LibraryPrimary.TButton", surface)):
        states = []
        for state in ("", "disabled", "pressed", "focus", "active"):
            flags = (state,) if state else ()
            fill = style.lookup(name, "background", flags)
            outline = style.lookup(name, "bordercolor", flags)
            states.append((state, (fill, outline, 2 if state == "focus" else 1)))
        install(name, 6, outside, states, [
            ("Button.padding", {"sticky": "nswe", "children": [
                ("Button.label", {"sticky": "nswe"}),
            ]}),
        ])

    install("Library.TCombobox", 6, surface, [
        ("", (surface, line)), ("disabled", (page, line)), ("focus", (surface, accent, 2)),
        ("pressed", (surface, accent)), ("active", (surface, border)),
    ], [
        ("Combobox.padding", {"sticky": "nswe", "children": [
            ("Combobox.downarrow", {"side": "right", "sticky": ""}),
            ("Combobox.textarea", {"sticky": "nswe"}),
        ]}),
    ])
