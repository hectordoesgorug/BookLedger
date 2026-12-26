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
        # Accent changes can occur without switching the underlying Tk theme.
        colors = tuple((state, tuple(values)) for state, values in states)
        element = f"BookLedger.{name}.{radius}.{abs(hash(colors))}.border"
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
        ("Toolbar.TFrame", 10, page), ("CatalogCard.TFrame", 8, page), ("LibraryPanel.TFrame", 10, page),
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

    # ttkbootstrap's default indicators are image elements with fixed colors.
    # Replace only those elements, keeping native check/radio labels, focus and events.
    primary = style.lookup("LibraryPrimary.TButton", "background")
    for control, names in (("Radiobutton", ("Accent.TRadiobutton",)),
                           ("Checkbutton", ("Settings.TCheckbutton", "Dialog.TCheckbutton"))):
        size = max(12, round(18 * scale))
        element = f"BookLedger.{control}.{size}.{abs(hash((surface, primary, border)))}.indicator"
        key = (theme, element)
        if key not in style._library_tiles:
            images = []
            for checked, disabled in ((False, False), (True, False), (False, True), (True, True)):
                tile = Image.new("RGBA", (72, 72))
                draw = ImageDraw.Draw(tile)
                fill = (line if disabled else primary) if checked else surface
                edge = fill if checked else border
                if control == "Radiobutton":
                    draw.ellipse((5, 5, 66, 66), fill=fill, outline=edge, width=4)
                    if checked:
                        draw.ellipse((26, 26, 45, 45), fill="white")
                else:
                    draw.rounded_rectangle((5, 5, 66, 66), radius=6, fill=fill, outline=edge, width=4)
                    if checked:
                        draw.line((19, 36, 30, 48, 54, 23), fill="white", width=7, joint="curve")
                images.append(ImageTk.PhotoImage(tile.resize((size, size), Image.Resampling.LANCZOS), master=style.master))
            ttk.Style.element_create(style, element, "image", images[0],
                                     ("disabled", "selected", images[3]), ("disabled", images[2]),
                                     ("selected", images[1]))
            style._library_tiles[key] = images
        for name in names:
            ttk.Style.layout(style, name, [(f"{control}.padding", {"sticky": "nswe", "children": [
                (element, {"side": "left", "sticky": ""}),
                (f"{control}.focus", {"side": "left", "sticky": "w", "children": [
                    (f"{control}.label", {"sticky": "nswe"}),
                ]}),
            ]})])


def round_badge(label, surface):
    """Keep the measured Tk text and its hit target over a rounded backing."""
    width, height = label.winfo_reqwidth(), label.winfo_reqheight()
    tile = Image.new("RGB", (width * 2, height * 2), surface)
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, width * 2 - 1, height * 2 - 1),
                                           radius=min(height // 2, 12), fill=label.cget("background"))
    label._badge = ImageTk.PhotoImage(tile.resize((width, height), Image.Resampling.LANCZOS), master=label)
    label.configure(image=label._badge, compound="center", anchor="center", padx=0, pady=0, bd=0)
