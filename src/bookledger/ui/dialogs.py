"""Native controls shared by BookLedger dialogs and library filters."""

from tkinter import ttk


def theme_popup(combo):
    # The native popdown is a Tk Listbox, separate from the ttk field.
    def apply_colors():
        style = ttk.Style(combo)
        popup = combo.tk.call("ttk::combobox::PopdownWindow", combo)
        combo.tk.call(f"{popup}.f.l", "configure",
                      "-background", style.lookup("Card.TFrame", "background"),
                      "-foreground", style.lookup("Intake.TLabel", "foreground"),
                      "-selectbackground", style.lookup("LibraryPrimary.TButton", "background"),
                      "-selectforeground", "white")

    combo.configure(postcommand=apply_colors)


def text_colors(parent):
    """Match classic Tk Text and Listbox controls to the current library palette."""
    style = ttk.Style(parent)
    return dict(background=style.lookup("Card.TFrame", "background") or "white",
                foreground=style.lookup("Card.TLabel", "foreground") or "black",
                selectbackground="#00766e", selectforeground="white",
                highlightbackground=style.lookup("Library.TCombobox", "bordercolor") or "#8aa6c2",
                highlightcolor=style.lookup("Metric.TLabel", "foreground") or "#00736f",
                highlightthickness=1, relief="flat", borderwidth=0, font=("Segoe UI", 10))


def wrap_to_width(label):
    def fit(event):
        if event.width > 1 and int(label.cget("wraplength")) != event.width:
            label.configure(wraplength=event.width)

    label.bind("<Configure>", fit, add="+")
