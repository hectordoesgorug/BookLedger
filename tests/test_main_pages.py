"""Exercise the production page builders without starting a listener or contacting GitHub."""

import os
import subprocess
import sys
import tkinter as tk
from tkinter import ttk
from unittest.mock import Mock

from bookledger import app as desktop
from bookledger.paths import AppPaths
from bookledger.ui.status_colors import ERROR_COLOR, status_color_for_theme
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
        resize_window(app, 1008, 681, "+0+0")
        monkeypatch.setattr(app.reports, "monthly_revenue", lambda *_: {1: 123456789, 28: 2000})
        monkeypatch.setattr(app.reports, "books_by_genre", lambda: [
            {"genre": "History and literature " * 5, "copy_count": 12},
            {"genre": "Art", "copy_count": 3},
        ])
        for label, theme in desktop.THEME_OPTIONS:
            app.show_page("Settings")
            app.theme_var.set(label)
            assert app._apply_theme_selection()
            app.update()
            notebook = app.settings_notebook
            assert len(notebook.tabs()) == 6
            activity = app._mobile_app_setup_panel.activity_text
            assert activity.cget("background") == app._surface
            assert app._provider_test_panel._status_theme == theme
            for i in range(6):
                notebook.select(i)
                app.update()
                tab = notebook.nametowidget(notebook.select())
                assert tab.winfo_ismapped()
                if i == 4:
                    assert app.poster_designer.template_combo.winfo_ismapped()
                    continue
                canvas = next(child for child in tab.winfo_children() if isinstance(child, tk.Canvas))
                body, = canvas.winfo_children()
                assert canvas.xview() == (0.0, 1.0), (
                    theme, i, app.winfo_fpixels("1i"), canvas.winfo_width(), body.winfo_reqwidth(),
                    [w.winfo_reqwidth() for w in body.winfo_children()]
                )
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
            app.show_page("Acquisitions")
            app.update()
            for panel in app.workspace.winfo_children():
                assert panel.winfo_y() + panel.winfo_height() <= app.workspace.winfo_height()
                assert panel.winfo_height() >= panel.winfo_reqheight()
            app.show_page("Sale History")
            app.update()
            assert app.tree.cget("style") == "Inventory.Treeview"
            assert tuple(app.tree["columns"]) == ("code", "title", "author", "sale_date", "sale_price")
            assert len([w for w in app.tree_container.winfo_children()
                        if isinstance(w, ttk.Scrollbar) and w.winfo_ismapped()]) == 2

            app.show_page("Reports")
            app.update()
            for chart in (app._revenue_canvas, app._genre_canvas):
                assert chart.cget("background") == app._surface
                assert chart.bbox("all")[0] >= 0
                assert chart.bbox("all")[2] <= chart.winfo_width()
            genre = app._genre_canvas
            labels = [genre.bbox(item) for item in genre.find_all()
                      if genre.type(item) == "text" and genre.itemcget(item, "text").startswith(("History", "Art"))]
            assert labels[0][3] < labels[1][1]

            app.show_page("About")
            app.update()
            assert app.about_text.tag_cget("body", "foreground") == app._foreground
            assert app.about_text.tag_cget("warning", "foreground") == status_color_for_theme(ERROR_COLOR, theme)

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
            assert not errors
    finally:
        app._close_application()
