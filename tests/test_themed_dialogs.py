import tkinter as tk
from tkinter import ttk

import pytest

from bookledger.app import BookLedgerApp
from bookledger.ui import dialogs


@pytest.mark.parametrize(
    "method, action, expected",
    [
        ("askyesno", "Yes", True), ("askyesno", "No", False),
        ("askyesno", "Escape", False), ("askyesno", "close", False),
        ("askyesnocancel", "Yes", True), ("askyesnocancel", "No", False),
        ("askyesnocancel", "Cancel", None), ("askyesnocancel", "Escape", None),
        ("askyesnocancel", "close", None), ("askstring", "OK", "PURGE"),
        ("askstring", "Escape", None), ("showinfo", "OK", "ok"),
        ("showerror", "close", "ok"), ("showwarning", "OK", "ok"),
    ],
)
def test_themed_dialog_choices_and_modal_restoration(method, action, expected):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Tk UI test requires a display: {exc}")
    root.theme_style = ttk.Style(root)
    BookLedgerApp._configure_style(root)
    parent = tk.Toplevel(root)
    field = ttk.Entry(parent)
    field.pack()
    parent.update()
    parent.grab_set()
    field.focus_force()
    parent.update()
    observed = []

    def interact():
        children = [w for w in parent.winfo_children() if isinstance(w, tk.Toplevel)]
        if not children or root.grab_current() != children[0]:
            root.after(10, interact)
            return
        dialog = children[0]
        body = dialog.winfo_children()[0]
        message = next(w for w in body.winfo_children() if isinstance(w, tk.Text))
        observed.append((str(dialog.transient()), message.cget("wrap"), message.cget("height")))
        if action == "Escape":
            dialog.event_generate("<Escape>")
        elif action == "close":
            dialog.tk.call(dialog.protocol("WM_DELETE_WINDOW"))
        else:
            if method == "askstring":
                next(w for w in body.winfo_children() if isinstance(w, ttk.Entry)).insert(0, "PURGE")
            actions = next(w for w in body.winfo_children() if isinstance(w, ttk.Frame))
            next(w for w in actions.winfo_children() if w.cget("text") == action).invoke()

    try:
        root.after(50, interact)
        result = getattr(dialogs, method)("Confirm Purge", "Path:\n" + "Long-folder/" * 35, parent=parent)
        assert result == expected
        assert observed and observed[0][0] == str(parent)
        assert observed[0][1] == "word"
        assert int(observed[0][2]) > 1
        assert root.grab_current() == parent
        parent.update()
        assert parent.focus_get() == field
    finally:
        root.destroy()
