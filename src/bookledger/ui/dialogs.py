"""Native controls shared by BookLedger dialogs and library filters."""

import tkinter as tk
from tkinter import ttk

from bookledger.ui.status_colors import ERROR_COLOR, SUCCESS_COLOR, WARNING_COLOR, status_color_for_theme


def _prompt(title, message, parent, *, choices, cancel, kind, entry=False):
    owner = parent.winfo_toplevel()
    previous_focus = owner.focus_get()
    previous_grab = owner.grab_current()
    previous_grab_status = previous_grab.grab_status() if previous_grab else None
    dialog = tk.Toplevel(owner)
    dialog.withdraw()
    dialog.title(title)
    if owner.winfo_viewable():
        dialog.transient(owner)
    style = ttk.Style(owner)
    dialog.configure(background=style.lookup('Card.TFrame', 'background') or 'white')
    body = ttk.Frame(dialog, style='Card.TFrame', padding=18)
    body.pack(fill='both', expand=True)
    body.columnconfigure(1, weight=1)
    color, icon = {
        'info': (None, 'ⓘ'), 'success': (SUCCESS_COLOR, '✓'),
        'warning': (WARNING_COLOR, '⚠'), 'error': (ERROR_COLOR, '✕'),
        'question': (None, '?'),
    }[kind]
    ink = status_color_for_theme(color, style.theme_use()) if color else style.lookup('Metric.TLabel', 'foreground')
    ttk.Label(body, text=icon, style='Dialog.TLabel', foreground=ink,
              font=('Segoe UI', 24, 'bold')).grid(row=0, column=0, sticky='n', padx=(0, 14))
    ttk.Label(body, text=title, style='Dialog.TLabel').grid(row=0, column=1, sticky='nw')
    # Text supports word wrapping and scrolling even for unusually long paths/errors.
    text = tk.Text(body, width=48, height=1, wrap='word', takefocus=True, **text_colors(owner))
    text.insert('1.0', message)
    text.configure(state='disabled')
    text.grid(row=1, column=1, sticky='nsew', pady=(8, 0))
    body.rowconfigure(1, weight=1)
    result = cancel
    value = tk.StringVar(master=dialog)
    field = None
    if entry:
        field = ttk.Entry(body, textvariable=value, style='Dialog.TEntry')
        field.grid(row=2, column=1, sticky='ew', pady=(10, 0))

    def finish(answer):
        nonlocal result
        result = value.get() if entry and answer is True else answer
        dialog.destroy()
        return "break"

    actions = ttk.Frame(body, style='Card.TFrame')
    actions.grid(row=3, column=0, columnspan=3, sticky='e', pady=(16, 0))
    buttons = []
    for label, answer in choices:
        button_style = 'Intake.LibraryPrimary.TButton' if answer is True or len(choices) == 1 else 'Filter.Library.TButton'
        if kind == 'warning' and answer is True:
            button_style = 'Danger.Filter.Library.TButton'
        button = ttk.Button(actions, text=label, style=button_style, width=9, command=lambda a=answer: finish(a))
        button.pack(side='left', padx=(6, 0))
        button.bind('<Return>', lambda _event, b=button: b.invoke())
        buttons.append(button)
    dialog.protocol('WM_DELETE_WINDOW', lambda: finish(cancel))
    dialog.bind('<Escape>', lambda _event: finish(cancel))
    for shortcut in ('<Control-n>', '<Control-f>', '<F5>'):
        dialog.bind(shortcut, lambda _event: "break")
    if field:
        field.bind('<Return>', lambda _event: finish(True))
    def center():
        dialog.update_idletasks()
        width, height = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
        x = max(0, owner.winfo_rootx() + (owner.winfo_width() - width) // 2)
        y = max(0, owner.winfo_rooty() + (owner.winfo_height() - height) // 2)
        dialog.geometry(f'+{x}+{y}')

    center()
    dialog.deiconify()
    try:
        dialog.wait_visibility()
        # The actual text width is available only after the dialog maps.
        dialog.update_idletasks()
        lines = text.count('1.0', 'end', 'displaylines')
        line_count = max(1, int(lines[0]) if lines else 1)
        text.configure(height=min(line_count, 14))
        if line_count > 14:
            scroll = ttk.Scrollbar(body, command=text.yview)
            scroll.grid(row=1, column=2, sticky='ns')
            text.configure(yscrollcommand=scroll.set)
        center()
        dialog.grab_set()
        (field or buttons[-1]).focus_set()
        dialog.wait_window()
    finally:
        if previous_grab and previous_grab.winfo_exists():
            if previous_grab_status == 'global':
                previous_grab.grab_set_global()
            else:
                previous_grab.grab_set()
        if previous_focus and previous_focus.winfo_exists():
            previous_focus.focus_set()
    return result


def showinfo(title, message, *, parent):
    kind = 'success' if any(word in title.lower() for word in ('complete', 'created', 'saved')) else 'info'
    return _prompt(title, message, parent, choices=(('OK', 'ok'),), cancel='ok', kind=kind)


def showwarning(title, message, *, parent):
    return _prompt(title, message, parent, choices=(('OK', 'ok'),), cancel='ok', kind='warning')


def showerror(title, message, *, parent):
    return _prompt(title, message, parent, choices=(('OK', 'ok'),), cancel='ok', kind='error')


def askyesno(title, message, *, parent):
    destructive = any(word in title.lower() for word in ('delete', 'discard', 'purge', 'reset', 'clear', 'restore', 'replace'))
    return _prompt(title, message, parent, choices=(('Yes', True), ('No', False)), cancel=False,
                   kind='warning' if destructive else 'question')


def askyesnocancel(title, message, *, parent):
    return _prompt(title, message, parent, choices=(('Yes', True), ('No', False), ('Cancel', None)),
                   cancel=None, kind='question')


def askstring(title, message, *, parent):
    return _prompt(title, message, parent, choices=(('OK', True), ('Cancel', None)), cancel=None,
                   kind='warning' if 'purge' in title.lower() else 'question', entry=True)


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
                selectbackground=style.lookup("LibraryPrimary.TButton", "background") or "#00766e", selectforeground="white",
                highlightbackground=style.lookup("Library.TCombobox", "bordercolor") or "#8aa6c2",
                highlightcolor=style.lookup("Metric.TLabel", "foreground") or "#00736f",
                highlightthickness=1, relief="flat", borderwidth=0, font=("Segoe UI", 10))


def wrap_to_width(label):
    def fit(event):
        if event.width > 1 and int(label.cget("wraplength")) != event.width:
            label.configure(wraplength=event.width)

    label.bind("<Configure>", fit, add="+")
