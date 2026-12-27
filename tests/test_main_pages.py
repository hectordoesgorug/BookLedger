"""Exercise the production page builders without starting a listener or contacting GitHub."""

import os
import subprocess
import sys
import time
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk
from unittest.mock import Mock

from PIL import Image

from bookledger import app as desktop
from bookledger.paths import AppPaths
from bookledger.ui.provider_diagnostic import MetadataProviderTestDialog, MetadataResult
from bookledger.ui.status_colors import ERROR_COLOR, SUCCESS_COLOR, status_color_for_theme
from bookledger.ui.updates import UpdatePage, UpdateResult


def test_main_pages_at_constrained_size(tmp_path, monkeypatch, resize_window):
    # ttkbootstrap keeps a process-wide Style tied to the first Tk interpreter.
    # Run one real application per process, just as the desktop entry point does.
    if not os.environ.get("BOOKLEDGER_PAGE_TEST_CHILD"):
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", __file__ + "::test_main_pages_at_constrained_size"],
            env={**os.environ, "BOOKLEDGER_PAGE_TEST_CHILD": "1"}, check=True, timeout=120,
        )
        return
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "profile"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "profile"))
    service = Mock(paired=False, connected=False, status="ready", candidates=[],
                   discovery_status="inactive", pairing_credential=None, needs_pairing_reset=False)
    monkeypatch.setattr(desktop, "MobileConnectionService", lambda *_args, **_kwargs: service)
    monkeypatch.setattr(desktop, "UpdatePage", lambda parent: UpdatePage(
        parent, checker=lambda version, _: UpdateResult("Unable to Check", version, message="Offline")
    ))
    app = desktop.BookLedgerApp(AppPaths(tmp_path))
    errors = []
    app.report_callback_exception = lambda _, error, _tb: errors.append(error)
    try:
        app.update()
        assert app.minsize() == (1000, 650)
        assert app.winfo_width() <= min(1280, app.maxsize()[0])
        assert app.winfo_height() <= min(850, app.maxsize()[1])
        maximum = app.maxsize()
        if maximum[0] >= 1280 and maximum[1] >= 850 and app.winfo_screenheight() >= 960:
            assert (app.winfo_width(), app.winfo_height()) == (1280, 850)
        limit = min(1008, maximum[0]), min(681, maximum[1])
        app.maxsize(*limit)
        desktop._size_main_window(app)
        app.update()
        assert (app.winfo_width(), app.winfo_height()) == limit
        app.maxsize(*maximum)
        resize_window(app, 1008, 681, "+0+0")
        assert app.sidebar.winfo_width() == 210
        expanded = app.workspace.winfo_width()
        app.lift()
        app.sidebar_toggle.focus_force()
        app.update()
        app.sidebar_toggle.event_generate("<KeyPress-Return>")
        app.update()
        assert app.sidebar.winfo_width() == 64, (app.focus_get(), errors)
        assert app.workspace.winfo_width() == expanded + 146
        assert app.mobile_connection_status_var.get() == "●"
        assert str(app._app_icon) in str(app.application_banner_button.cget("image"))
        for name in ("Catalog", "Inventory", "Dashboard"):
            button = app.nav_buttons[name]
            button.invoke()
            app.update()
            assert app.current_page == name
            assert button.cget("style") == "SidebarActive.TButton"
            assert str(button.cget("compound")) == "none" and button.cget("image")
            assert button.bind("<Enter>") and button.winfo_ismapped()
            assert app.sidebar.winfo_width() == 64
        app.sidebar_toggle.invoke()
        app.update()
        assert app.workspace.winfo_width() == expanded
        assert str(app.nav_buttons["Dashboard"].cget("compound")) == "left"
        service.active_port = 43821
        service.candidates = [SimpleNamespace(interface="Test", address="192.0.2.1")]
        service.paired_device_name = "Test phone"
        monkeypatch.setattr(app.reports, "monthly_revenue", lambda *_: {1: 123456789, 28: 2000})
        monkeypatch.setattr(app.reports, "earliest_recorded_book_date", lambda: desktop.date(2000, 1, 1))
        breakdown = Mock(side_effect=lambda field: [
            {field: "History and literature " * 5, "copy_count": 12},
            {field: "Art", "copy_count": 3},
        ] + [{field: str(i), "copy_count": 1} for i in range(20)] if field != "location" else [])
        monkeypatch.setattr(app.reports, "copy_breakdown", breakdown)
        browser = Mock(return_value=True)
        monkeypatch.setattr(desktop.webbrowser, "open", browser)
        _check_global_search(app, monkeypatch)
        exported = Mock()
        monkeypatch.setattr(app, "export_apk", exported)
        for label, theme in desktop.THEME_OPTIONS:
            app.show_page("Settings")
            app.settings_notebook.select(5)
            app.update()
            appearance = next(w for w in _descendants(app.settings_notebook)
                              if isinstance(w, ttk.Radiobutton) and w.cget("text") == label)
            appearance.invoke()
            app.update()
            assert app._active_theme == theme
            assert app.global_search.get() == app.search_entry.get() == "BL-000003"
            assert not app.search_entry.winfo_children()[0].winfo_ismapped()
            notebook = app.settings_notebook
            notebook.select(5)
            app.update()
            for name, (base, light, dark, _) in desktop.ACCENTS.items():
                swatch = next(w for w in _descendants(notebook)
                              if isinstance(w, ttk.Radiobutton) and w.cget("text") == name)
                swatch.invoke()
                app.update()
                assert swatch.instate(["selected"])
                assert app.settings_notebook is notebook and notebook.index("current") == 5
                assert app.theme_style.lookup("Metric.TLabel", "foreground") == (dark if theme == "bootstrap-dark" else light)
                assert app.theme_style.lookup("LibraryPrimary.TButton", "background") == base
                assert app.theme_style.lookup("Error.TLabel", "foreground") == status_color_for_theme(ERROR_COLOR, theme)
                assert app.config_store.get(("preferences", "accent")) == name
                assert app.global_search.get() == "BL-000003"
            app.accent_var.set("Teal")
            assert app._apply_accent_selection()
            notebook.select(0)
            app.update()
            assert len(notebook.tabs()) == 6
            mobile = app._mobile_app_setup_panel
            _check_pairing_geometry(app, mobile, service)
            _check_steps(app, mobile)
            mobile.export_button.invoke()
            exported.assert_called_once_with()
            exported.reset_mock()
            activity = mobile.activity_text
            assert activity.cget("background") == app._surface
            for i in range(6):
                notebook.select(i)
                app.update()
                tab = notebook.nametowidget(notebook.select())
                assert tab.winfo_ismapped()
                if i == 4:
                    _check_poster(app)
                    continue
                canvas = next(child for child in tab.winfo_children() if isinstance(child, tk.Canvas))
                body, = canvas.winfo_children()
                assert canvas.xview() == (0.0, 1.0), (
                    theme, i, app.winfo_fpixels("1i"), canvas.winfo_width(), body.winfo_reqwidth(),
                    [w.winfo_reqwidth() for w in body.winfo_children()]
                )
                if i == 1:
                    assert app._provider_test_panel._status_theme == theme
                    explanations = [w for w in _descendants(tab) if isinstance(w, ttk.Label)
                                    and str(w.cget("text")).startswith(("Enabled sources are", "Test one provider"))]
                    assert len(explanations) == 2
                    widths = [w.winfo_width() for w in explanations]
                    assert all(int(w.cget("wraplength")) == w.winfo_width() - 4 for w in explanations)
                    app.sidebar_toggle.invoke()
                    app.update()
                    assert all(w.winfo_width() > width for w, width in zip(explanations, widths))
                    assert all(int(w.cget("wraplength")) == w.winfo_width() - 4 for w in explanations)
                    app.sidebar_toggle.invoke()
                    app.update()
                    _check_diagnostics(app, theme)
                if i == 5:
                    app.currency_selector.event_generate("<FocusIn>")
                    app.update()
                    assert canvas.yview()[0] > 0
                canvas.yview_moveto(1)
                app.update()
                assert canvas.yview()[1] == 1
                if i == 5:
                    assert app.currency_selector.winfo_rooty() >= canvas.winfo_rooty()
                    assert app.currency_selector.winfo_rooty() + app.currency_selector.winfo_height() <= (
                        canvas.winfo_rooty() + canvas.winfo_height()
                    )
            for page in ("Catalog", "Inventory"):
                app.show_page(page)
                app.update()
                _check_filter_popups(app)
            app.show_page("Acquisitions")
            app.update()
            acquisition_canvas = next(w for w in app.workspace.winfo_children() if isinstance(w, tk.Canvas))
            panels = acquisition_canvas.winfo_children()[0].winfo_children()
            assert len(panels) == 3
            for panel in panels:
                assert panel.winfo_height() >= panel.winfo_reqheight()
            acquisition_canvas.yview_moveto(1)
            app.update()
            mobile_button = next(w for w in panels[2].winfo_children()[1].winfo_children() if isinstance(w, ttk.Button))
            assert mobile_button.winfo_rooty() + mobile_button.winfo_height() <= acquisition_canvas.winfo_rooty() + acquisition_canvas.winfo_height()
            mobile_button.invoke()
            app.update()
            assert app.current_page == "Settings" and app.settings_notebook.index("current") == 0
            app.show_page("Sale History")
            app.update()
            assert app.tree.cget("style") == "Inventory.Treeview"
            assert tuple(app.tree["columns"]) == ("code", "title", "author", "sale_date", "sale_price")
            assert len([w for w in app.tree_container.winfo_children()
                        if isinstance(w, ttk.Scrollbar) and w.winfo_ismapped()]) == 2

            app.show_page("Reports")
            app.update()
            _check_reports(app, breakdown, label, theme)

            app.show_page("About")
            app.update()
            _check_about(app, browser)
            assert app.about_text.tag_cget("body", "foreground") == app._foreground
            assert app.about_text.tag_cget("warning", "foreground") == status_color_for_theme(ERROR_COLOR, theme)

            for index, (_, title, _) in enumerate(desktop.ABOUT_GUIDE_PAGES):
                app._show_about_manual_page(index)
                assert app.about_heading_label.cget("text") == title
                assert app.about_text.get("1.0", "end-1c").strip()
            app.show_page("Update")
            app.update()
            page, = app.workspace.winfo_children()
            page.state_text.set("Failed")
            assert str(page.status_heading.cget("foreground")) == status_color_for_theme(ERROR_COLOR, theme)
            actions = page.retry.master
            assert actions.grid_size()[1] >= 2
            for button in actions.winfo_children():
                assert button.winfo_width() >= button.winfo_reqwidth()
                assert button.winfo_x() + button.winfo_width() <= actions.winfo_width()
            original_height = page.notes.winfo_height()
            page.place(x=0, y=0, width=740, height=780)
            app.update()
            assert page.notes.winfo_height() > original_height
            assert actions.winfo_rooty() >= page.notes.winfo_rooty() + page.notes.winfo_height()
            assert actions.winfo_rooty() + actions.winfo_height() <= page.winfo_rooty() + page.winfo_height()
            _check_dialogs(app, monkeypatch, theme)
            assert not errors
    finally:
        app._close_application()


def _descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from _descendants(child)


def _check_reports(app, breakdown, label, theme):
    buttons = app._report_buttons
    assert list(buttons) == ["Monthly Revenue", "Genre", "Format", "Condition", "Location"]
    assert app._report_view == "Monthly Revenue"
    assert app._report_next.instate(["disabled"])
    app._report_prev.invoke()
    month = app._month_shift(app._report_today, -1)
    assert app._report_month == month
    breakdown.reset_mock()
    other = next(name for name, key in desktop.THEME_OPTIONS if key != theme)
    ribbon_width = buttons["Monthly Revenue"].master.winfo_width()
    for name, button in buttons.items():
        if name in ("Genre", "Format"):
            button.focus_force()
            app.update()
            button.event_generate("<space>" if name == "Genre" else "<Return>")
        else:
            button.invoke()
        app.update()
        chart = app._revenue_canvas if name == "Monthly Revenue" else app._breakdown.canvas
        assert chart.winfo_ismapped()
        assert app._revenue_canvas.winfo_ismapped() != app._breakdown.canvas.winfo_ismapped()
        assert chart.cget("background") == app._surface
        assert chart.bbox("all")[0] >= 0
        assert chart.bbox("all")[2] <= chart.winfo_width()
        assert chart.bbox("all")[3] <= chart.winfo_height()
        assert button.winfo_width() >= button.winfo_reqwidth()
        assert button.master.winfo_width() == ribbon_width
        assert [key for key, b in buttons.items() if "Primary" in b.cget("style")] == [name]
        if name == "Location":
            assert chart.itemcget(chart.find_all()[0], "text") == "No inventory data"
        elif name != "Monthly Revenue":
            assert app._breakdown.heading.cget("text") == f"Books by {name}"
            labels = [chart.bbox(item) for item in chart.find_all()
                      if chart.type(item) == "text" and chart.itemcget(item, "text").startswith(("History", "Art"))]
            assert labels[0][3] < labels[1][1]
            assert chart.winfo_height() > app.workspace.winfo_height()
            page = next(w for w in app.workspace.winfo_children() if isinstance(w, tk.Canvas))
            page.yview_moveto(1)
            app.update()
            assert chart.winfo_rooty() + chart.bbox("all")[3] <= page.winfo_rooty() + page.winfo_height()
            page.yview_moveto(0)
        width = chart.winfo_width()
        app.sidebar_toggle.invoke()
        app.update()
        assert chart.winfo_width() > width and app._report_view == name
        app.sidebar_toggle.invoke()
        for target in (other, label):
            app.theme_var.set(target)
            assert app._apply_theme_selection()
            app.update()
            assert app._report_view == name and chart.cget("background") == app._surface
            assert app._report_month == month
    buttons["Genre"].invoke()
    buttons["Monthly Revenue"].invoke()
    app.update()
    assert app._report_month_label.cget("text") == month.strftime("%B %Y")
    assert [call.args[0] for call in breakdown.call_args_list] == ["genre", "format", "condition", "location"]
    app._report_next.invoke()
    assert app._report_month == app._report_today


def _check_global_search(app, monkeypatch):
    entry = app.search_entry
    hint, = entry.winfo_children()
    assert hint.cget("text") == "Search books (title, author, ID) . . ."
    assert hint.winfo_ismapped() and hint.winfo_reqwidth() + 12 <= entry.winfo_width()
    assert app.global_search.get() == entry.get() == ""
    lookup = Mock(wraps=app.catalog.list_copies)
    monkeypatch.setattr(app.catalog, "list_copies", lookup)
    app.sidebar_toggle.focus_force()
    app.update()
    app.sidebar_toggle.event_generate("<Control-f>")
    app.update()
    assert app.focus_get() == entry
    assert not hint.winfo_ismapped()
    entry.event_generate("<Return>")
    app.update()
    assert app.current_page == "Catalog" and lookup.call_args.args[0] == ""
    entry.insert(0, "BL-000003")
    entry.event_generate("<Return>")
    app.update()
    assert lookup.call_args.args[0] == "BL-000003"
    entry.delete(0, "end")
    app.update()
    assert not hint.winfo_ismapped()
    app.sidebar_toggle.focus_force()
    app.update()
    assert hint.winfo_ismapped()
    hint.event_generate("<Button-1>")
    app.update()
    assert app.focus_get() == entry and not hint.winfo_ismapped()
    app.sidebar_toggle.focus_force()
    app.update()
    app.global_search.set("BL-000003")
    app.update()
    assert not hint.winfo_ismapped()
    app._clear_filters()
    app.update()
    assert hint.winfo_ismapped() and lookup.call_args.args[0] == ""
    app.global_search.set("BL-000003")
    for page, *_ in desktop.NAVIGATION_ITEMS:
        app.show_page(page)
        app.update()
        assert bool(app.search_frame.winfo_ismapped()) == (page not in desktop.SEARCH_HIDDEN_PAGES)
        assert app.global_search.get() == "BL-000003"
        if page in desktop.SEARCH_HIDDEN_PAGES:
            app.sidebar_toggle.focus_force()
            app.update()
            app.sidebar_toggle.event_generate("<Control-f>")
            app.update()
            assert app.current_page == "Catalog" and app.focus_get() == entry


def _check_steps(app, mobile):
    assert len(mobile._step_icons) == 5
    positions = set()
    for row, (icon, _) in enumerate(mobile._step_icons):
        assert icon.cget("image") and icon.winfo_ismapped()
        line, = icon.master.grid_slaves(row=row, column=1)
        assert line.cget("text").startswith(f"{row + 1}.")
        assert line.cget("style") == "Detail.TLabel"
        positions.add((icon.winfo_x(), line.winfo_x()))
        assert line.winfo_width() >= line.winfo_reqwidth()
    assert len(positions) == 1
    guide = icon.master.master
    notes = " ".join(w.cget("text") for w in guide.winfo_children() if isinstance(w, ttk.Label))
    assert "Windows Firewall" in notes and "authenticated but unencrypted" in notes


def _check_about(app, browser):
    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    widgets = list(descendants(app.workspace))
    labels = {w.cget("text"): w for w in widgets if isinstance(w, ttk.Label)}
    text = " ".join(labels)
    assert "© 2026 hectordoesgorug" in text and "MIT License" in text
    assert "ChatGPT" not in text
    teal = app.theme_style.lookup("Metric.TLabel", "foreground")
    for title in ("License and credits", "BookLedger User Guide", app.about_heading_label.cget("text")):
        assert str(labels[title].cget("foreground")) == teal
    buttons = [w for w in widgets if isinstance(w, ttk.Button) and w.cget("style") == "About.Dashboard.TButton"]
    assert [w.cget("text") for w in buttons] == ["Adding Books", "Catalog and Inventory", "Sales and Reports", "Settings"]
    for index, button in enumerate(buttons, 1):
        assert button.winfo_width() >= button.winfo_reqwidth()
        assert app.theme_style.lookup(button.cget("style"), "foreground") == teal
        button.invoke()
        assert app.about_page_index == index
        assert app.about_page_count.cget("text") == f"{index + 1} of 10"
    assert app.about_heading_label.cget("text") == "Settings and customization"
    app.about_back_button.invoke()
    assert app.about_page_index == 3
    app.about_next_button.invoke()
    assert app.about_page_index == 4
    for title, filename in (("LICENSE", "LICENSE"), ("THIRD PARTY NOTICES", "THIRD_PARTY_NOTICES.md")):
        link = labels[title]
        link.focus_force()
        app.update()
        link.event_generate("<Button-1>" if title == "LICENSE" else "<Return>")
        browser.assert_called_once_with("https://github.com/hectordoesgorug/BookLedger/blob/main/" + filename, new=2)
        browser.reset_mock()


def _check_diagnostics(app, theme):
    dialog = MetadataProviderTestDialog(app)
    dialog.geometry("420x500")
    app.update()
    try:
        for panel in (app._provider_test_panel, dialog):
            assert panel.provider_combo.cget("style") == "Library.TCombobox"
            assert panel.isbn_entry.cget("style") == "Search.TEntry"
            panel.test_button.invoke()
            assert "Enter an ISBN" in panel.validation_var.get()
            panel.isbn_var.set("9780140449136")
            panel._set_busy(True)
            assert panel.test_button.instate(["disabled"])
            result = MetadataResult("Retrieved", {"title": "Sample"})
            panel._finish_result(panel._operation_id, panel._providers[0], result, 3.5)
            assert panel._field_status_vars["Title"].get() == "OK"
            assert str(panel._field_status_labels["Title"].cget("foreground")) == status_color_for_theme(SUCCESS_COLOR, theme)
            assert panel.fetch_time_var.get() == "3.50 seconds"
            assert str(panel.fetch_time_label.cget("foreground")) == status_color_for_theme(ERROR_COLOR, theme)
            assert panel.provider_combo.instate(["readonly", "!disabled"])
            panel.clear_button.invoke()
            assert panel.isbn_var.get() == ""
        dialog.validation_var.set("Long diagnostic message " * 30)
        app.update()
        canvas = next(child for child in dialog.winfo_children() if isinstance(child, tk.Canvas))
        assert canvas.yview()[1] < 1
        canvas.yview_moveto(1)
        app.update()
        assert dialog.close_button.winfo_rooty() + dialog.close_button.winfo_height() <= canvas.winfo_rooty() + canvas.winfo_height()
    finally:
        dialog.destroy()
        # Settle focus restoration before the Settings scroll assertions.
        app.update()


def _check_poster(app):
    designer = app.poster_designer
    assert designer.template_combo.winfo_ismapped()
    assert designer.font_spin.winfo_ismapped()
    assert designer.font_spin.cget("style") == "Poster.TSpinbox"
    canvas = designer.canvas
    assert canvas.winfo_width() > 100 and canvas.winfo_height() > 100
    designer.background = Image.new("RGB", (600, 750), "white")
    designer._append_element("Title")
    item, = designer.elements
    assert designer._scene_geometry()[0] == (600, 750)
    for tag, keys in (("element-0", ("x", "y")), ("resize-handle", ("w", "h"))):
        left, top, right, bottom = canvas.bbox(tag)
        x, y = (left + right) // 2, (top + bottom) // 2
        old = [item[key] for key in keys]
        canvas.event_generate("<Motion>", x=x, y=y)
        canvas.event_generate("<ButtonPress-1>", x=x, y=y)
        canvas.event_generate("<B1-Motion>", x=x + 10, y=y + 10)
        canvas.event_generate("<ButtonRelease-1>", x=x + 10, y=y + 10)
        assert all(item[key] > value for key, value in zip(keys, old))
        assert designer._drag is None


def _check_filter_popups(app):
    toolbar = next(w for w in app.workspace.winfo_children() if w.cget("style") == "Toolbar.TFrame")
    assert app.theme_style.layout("Toolbar.TFrame")[0][0].startswith("BookLedger.")
    combos = [w for w in toolbar.winfo_children() if isinstance(w, ttk.Combobox)]
    assert len(combos) == (5 if app.current_page == "Catalog" else 4)
    _check_popups(app, combos)


def _check_popups(app, combos):
    for combo in combos:
        # Settle focus and any pending layout changes before posting the native popup.
        combo.focus_force()
        app.update()
        previous = combo.get()
        app.tk.call("ttk::combobox::Post", combo)
        try:
            app.update()
            popup = app.tk.call("ttk::combobox::PopdownWindow", combo)
            box = f"{popup}.f.l"
            assert app.tk.call("winfo", "ismapped", box)
            for option, expected in (("background", app._surface), ("foreground", app._foreground),
                                     ("selectbackground", app._primary), ("selectforeground", "white")):
                assert str(app.tk.call(box, "cget", "-" + option)) == expected
            app.tk.call("event", "generate", box, "<KeyPress-Escape>")
            app.update()
            assert not app.tk.call("winfo", "ismapped", box)
            assert combo.get() == previous
        finally:
            app.tk.call("ttk::combobox::Unpost", combo)


def _check_pairing_geometry(app, mobile, service):
    heights = set()
    mobile.clipboard_clear = Mock()
    mobile.clipboard_append = Mock()
    left, = mobile.grid_slaves(row=2, column=0)
    right = mobile.qr_label.master.master
    for state in ("active", "expired", "paired", "active", "expired"):
        service.paired = state == "paired"
        service.status = "paired" if service.paired else "ready"
        service.pairing_credential = "example-" + "x" * 35 if state == "active" else None
        service.pairing_expires_at = time.monotonic() + 120
        mobile.after_cancel(mobile._refresh_after_id)
        mobile._refresh_view()
        app.update()
        assert left.winfo_height() == right.winfo_height()
        heights.add(right.winfo_height())
        assert mobile.copy_button.instate(["!disabled" if state == "active" else "disabled"])
        if state == "active":
            assert mobile.qr_label.winfo_height() >= mobile._qr_image.height()
            assert service.pairing_credential in mobile.credential_var.get()
            mobile.copy_button.invoke()
            mobile.clipboard_append.assert_called_once_with(service.pairing_credential)
            mobile.clipboard_append.reset_mock()
        elif state == "expired":
            mobile.refresh_button.invoke()
            service.refresh_pairing_credential.assert_called_once_with()
            service.refresh_pairing_credential.reset_mock()
        assert str(mobile.credential_label.cget("anchor")) == "center"
        assert mobile.credential_label.winfo_height() >= mobile.credential_label.winfo_reqheight()
    assert len(heights) == 1

def _check_dialogs(app, monkeypatch, theme):
    def descendants(parent):
        for child in parent.winfo_children():
            yield child
            yield from descendants(child)

    def latest():
        app.update()
        return [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)][-1]

    def button(dialog, name):
        return next(w for w in descendants(dialog) if isinstance(w, ttk.Button) and w.cget("text") == name)

    with monkeypatch.context() as patch:
        opened = Mock()
        patch.setattr(app.catalog, "get_copy", lambda copy_id: {"status": "Listed"} if copy_id == 42 else None)
        patch.setattr(app, "open_copy_details", opened)
        menus = []
        patch.setattr(tk.Menu, "tk_popup", lambda menu, x, y: menus.append(menu))
        app.show_copy_context_menu(42, 10, 20)
        menu, = menus
        for key, color in (("background", app._surface), ("foreground", app._foreground),
                           ("activebackground", app._primary), ("activeforeground", "white"),
                           ("disabledforeground", "#8394a6" if theme == "bootstrap-dark" else "#718096")):
            assert str(menu.cget(key)) == color
        assert menu.entrycget(3, "state") == "disabled"
        assert menu.entrycget(3, "label") == "Mark as Listed (Current)"
        menu.invoke(0)
        opened.assert_called_once_with(42)
        menu.destroy()

    app.open_add_form()
    form = latest()
    form.geometry("960x700+0+0")
    app.update()
    assert form._widgets["title"].master == form.bibliographic_panel
    assert form._widgets["format"].master == form.physical_panel
    assert form.bibliographic_panel.winfo_y() + form.bibliographic_panel.winfo_height() < form.physical_panel.winfo_y()
    assert form.actions_panel.winfo_y() > form.physical_panel.winfo_y() + form.physical_panel.winfo_height()
    for action in (form.save_button, form.refresh_button, form.clear_button, form.cancel_button):
        assert action.cget("image") and action.winfo_width() >= action.winfo_reqwidth()
    form._populate_validation({"title": "Title is required.", "format": "Format is required."})
    form._set_provider_status("Open Library", "Lookup failed")
    app.update()
    assert app.grab_current() == form
    assert form._widgets["format"].instate(["invalid", "readonly"])
    assert form._widgets["book_details"].cget("background") == app._surface
    assert form.photo_preview.cget("background") == app._preview
    error = status_color_for_theme(ERROR_COLOR, theme)
    assert str(form.provider_status_labels["Open Library"].cget("foreground")) == error
    assert app.theme_style.lookup("Error.TLabel", "foreground") == error
    form._populate_validation({})
    assert form._widgets["format"].instate(["!invalid", "readonly"])
    _check_popups(app, [form._widgets["genre"]])
    form.cancel_button.focus_force()
    app.update()
    canvas = form.body.master
    assert form.cancel_button.winfo_rooty() + form.cancel_button.winfo_height() <= canvas.winfo_rooty() + canvas.winfo_height()
    form.cancel_button.invoke()
    assert not form.winfo_exists()

    row = dict(copy_code="BL-000042", copy_id=42, copy_number=2, title="The Sea " * 12,
               author="A. Writer", status="Sold", display_price_minor=12345, book_details="A story. " * 300)
    with monkeypatch.context() as patch:
        patch.setattr(app.catalog, "get_copy_details", lambda key: row if key == 42 else None)
        app.open_copy_details(42)
        details = latest()
        text = next(w for w in descendants(details) if isinstance(w, tk.Text))
        assert text.cget("state") == "disabled" and text.cget("background") == app._surface
        contents = text.get("1.0", "end-1c")
        for value in (row["title"], row["author"], row["copy_code"], "Status: Sold", "Internal Copy ID: 42",
                      app.money(12345), row["book_details"], "Sale History / Void Log"):
            assert value in contents
        assert any(isinstance(w, ttk.Scrollbar) and w.winfo_ismapped() for w in descendants(details))
        button(details, "Close").invoke()

        def respond(dialog):
            app.update()
            assert app.grab_current() == dialog
            confirm = button(dialog, "Confirm")
            assert confirm.instate(["disabled"])
            if theme == "clam":
                button(dialog, "Cancel").invoke()
                return
            reason = next(w for w in descendants(dialog) if isinstance(w, ttk.Combobox))
            reason.set("Returned Order")
            reason.event_generate("<<ComboboxSelected>>")
            assert confirm.instate(["!disabled"])
            confirm.invoke()

        patch.setattr(app, "wait_window", respond)
        assert app._ask_sale_void_reason(row, "Available") == (None if theme == "clam" else "Returned Order")

    app._open_currency_conversion()
    dialog = latest()
    assert app.grab_current() == dialog
    _check_popups(app, [w for w in descendants(dialog) if isinstance(w, ttk.Combobox)])
    button(dialog, "Preview and Convert…").invoke()
    app.update()
    assert any(isinstance(w, ttk.Label) and "identical" in w.cget("text") for w in descendants(dialog))
    button(dialog, "Cancel").invoke()
    assert not dialog.winfo_exists()
