from __future__ import annotations

import os
import socket
import subprocess
import sys
import tkinter as tk
import urllib.error
from unittest.mock import Mock
from dataclasses import replace
from pathlib import Path
import re
from types import SimpleNamespace
from tkinter import ttk

import pytest

from bookledger import app as app_module
from bookledger.app import BookLedgerApp
from bookledger.paths import AppPaths
from bookledger.services.open_library import OpenLibraryProvider
from bookledger.provider_registry import PROVIDER_REGISTRY
from bookledger.services.metadata_contract import MetadataResult
from bookledger.services.archive_org import ArchiveOrgProvider
from bookledger.ui.provider_diagnostic import (
    DIAGNOSTIC_TIMEOUT_SECONDS,
    DIAGNOSTIC_TIMEOUT_GRACE_MS,
    FIELD_DEFINITIONS,
    FIELD_COLORS,
    MetadataProviderTestDialog,
    TIME_FAST_COLOR,
    TIME_SLOW_COLOR,
    diagnostic_field_statuses,
    diagnostic_overall_status,
    diagnostic_result_detail,
    elapsed_color,
)


@pytest.fixture(scope="module")
def tk_root():
    try:
        root = tk.Tk()
        root.withdraw()
    except tk.TclError as exc:
        pytest.skip(f"Tk UI tests require an available Tk runtime and display: {exc}")
    ttk_library = Path(str(root.tk.getvar("tk_library"))) / "ttk"
    if not (ttk_library / "sizegrip.tcl").is_file():
        root.destroy()
        pytest.skip("Tk UI tests require the complete Tcl/Tk library; ttk/sizegrip.tcl is missing")
    yield root
    try:
        root.destroy()
    except tk.TclError:
        pass


@pytest.fixture
def dialog(tk_root):
    widget = MetadataProviderTestDialog(tk_root)
    yield widget
    try:
        widget.destroy()
    except tk.TclError:
        pass


class DeferredThread:
    instances = []

    def __init__(self, *, target, **_kwargs):
        self.target = target
        self.started = False
        self.instances.append(self)

    def start(self):
        self.started = True


class ImmediateThread:
    def __init__(self, *, target, **_kwargs):
        self.target = target

    def start(self):
        self.target()


def _walk_widgets(widget):
    for child in widget.winfo_children():
        yield child
        yield from _walk_widgets(child)


def test_settings_tabs_relocate_controls_and_render_poster_designer(tmp_path, monkeypatch):
    # ttkbootstrap's Style singleton belongs to the actual app interpreter.
    if not os.environ.get("BOOKLEDGER_DIAGNOSTIC_SETTINGS_CHILD"):
        subprocess.run(
            [sys.executable, "-m", "pytest", "-q", __file__ + "::test_settings_tabs_relocate_controls_and_render_poster_designer"],
            env={**os.environ, "BOOKLEDGER_DIAGNOSTIC_SETTINGS_CHILD": "1"},
            check=True, timeout=120,
        )
        return
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "profile"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "profile"))
    service = Mock(paired=False, connected=False, status="ready", candidates=[],
                   discovery_status="inactive", pairing_credential=None, needs_pairing_reset=False)
    monkeypatch.setattr(app_module, "MobileConnectionService", lambda *_args, **_kwargs: service)
    app = BookLedgerApp(AppPaths(tmp_path / "library"))
    try:
        _check_settings_tabs(app, monkeypatch)
    finally:
        app._close_application()


def _check_settings_tabs(harness, monkeypatch):
    tk_root = harness
    monkeypatch.setattr(harness.catalog, "value_assignment_count",
                        lambda kind, value: int(kind == "genre" and value == "Science"))
    monkeypatch.setattr(harness.lifecycle, "trash_count", lambda: 1)
    actions = []
    for name in (
        "create_backup", "verify_database", "restore_backup", "restore_latest", "clear_trash",
        "purge_data", "retry_storage_recovery", "export_inventory_csv", "view_log", "clear_log",
        "_toggle_logging", "_save_provider_settings", "_restore_provider_defaults",
        "_save_google_books_key", "_remove_google_books_key", "_test_google_books_lookup",
    ):
        setattr(harness, name, lambda action=name: actions.append(action))
    harness._show_api_help = lambda provider: actions.append(("help", provider))
    harness._logging_enabled = False
    harness._logging_warning = ""
    harness._configuration_warnings = ()
    harness._load_google_books_key = lambda: ""

    harness.show_page("Settings")
    tk_root.geometry("1280x800")
    tk_root.deiconify()
    tk_root.update()
    notebook = harness.settings_notebook
    assert notebook.winfo_width() >= 700
    assert notebook.winfo_height() >= 450
    expected_tabs = (
        "Mobile App Setup", "Metadata Sources", "API Management", "Storage and Backup", "Poster Setup", "Preferences",
    )
    assert tuple(notebook.tab(index, "text") for index in range(len(expected_tabs))) == expected_tabs
    assert notebook.index(notebook.select()) == 0
    tabs = [notebook.nametowidget(tab) for tab in notebook.tabs()]
    assert tabs[0].winfo_children()
    assert all(not tab.winfo_children() for tab in tabs[1:])
    for index in range(1, len(tabs)):
        notebook.select(index)
        tk_root.update()
        assert tabs[index].winfo_children()
        assert all(not tab.winfo_children() for tab in tabs[index + 1:])
    children = [tab.winfo_children() for tab in tabs]
    for index, tab in enumerate(tabs):
        notebook.select(index)
        tk_root.update()
        assert tab.winfo_children() == children[index]
    assert {descriptor.name for descriptor in PROVIDER_REGISTRY if descriptor.implemented} == {
        "Open Library", "Google Books", "Archive.org", "Booktopia", "Bigbook", "Hardcover",
    }

    def tab_widgets(index):
        return tuple(_walk_widgets(notebook.nametowidget(notebook.tabs()[index])))

    def texts(index):
        return tuple(str(widget.cget("text")) for widget in tab_widgets(index) if "text" in widget.keys())

    mobile_text = " ".join(texts(0))
    assert all(name in mobile_text for name in ("Export APK", "Copy pairing code", "New pairing code", "Unpair device"))
    metadata_text = " ".join(texts(1))
    for name in ("Open Library", "Google Books", "Archive.org", "Booktopia", "Bigbook", "Hardcover", "ISBNdb", "WorldCat", "Goodreads", "ISBN Lookup Test"):
        assert name in metadata_text
    assert "Internet Archive — planned; not integrated." not in metadata_text
    api_text = " ".join(texts(2))
    for name in ("Google Books API key", "Bigbook API key", "Hardcover API token"):
        assert name in api_text
    storage_text = " ".join(texts(3))
    for name in ("Back Up Now", "Export to CSV…", "Verify Database", "Restore Backup…", "Undo Delete", "Clear Trash…", "Purge Data…", "Retry Recovery", "View Log", "Clear Log…", "Enable Logging"):
        assert name in storage_text
    assert "Data folder:" not in storage_text and "Database:" not in storage_text and "Open Data Folder" not in storage_text
    assert "Google Books API key" not in storage_text
    poster_text = " ".join(texts(4))
    assert all(name in poster_text for name in ("Upload Background", "Save as New Template", "Discard Template", "Select Template", "Title", "Photo"))
    preferences_text = " ".join(texts(5))
    assert all(name in preferences_text for name in ("Genre", "Format", "Location", "Appearance", "Accent color", "Light", "Dark"))
    assert "Preview" not in preferences_text
    assert "not available yet" not in preferences_text
    assert "Manage Locations" not in preferences_text
    preference_widgets = tab_widgets(5)
    science_row = next(
        widget for widget in preference_widgets
        if isinstance(widget, ttk.Label) and widget.cget("text") == "Science"
    ).master
    delete_button = next(
        widget for widget in science_row.winfo_children()
        if isinstance(widget, ttk.Button) and widget.cget("text") == "Delete"
    )
    assert delete_button.instate(("disabled",))
    assert delete_button.bind("<Enter>")
    assert not any(
        isinstance(widget, ttk.Label) and widget.cget("text") == "ⓘ"
        for widget in science_row.winfo_children()
    )
    assert [widget.cget("text") for widget in preference_widgets if isinstance(widget, ttk.Radiobutton)] == ["Light", "Dark", "Teal", "Blue", "Purple", "Amber", "Rose"]
    provider_combo = next(
        widget for widget in tab_widgets(1)
        if isinstance(widget, ttk.Combobox)
        and "Archive.org" in tuple(widget.cget("values"))
    )
    assert tuple(provider_combo.cget("values")) == tuple(item.name for item in PROVIDER_REGISTRY)

    # Merely changing tabs does not invoke any Settings operation.
    for index in range(len(expected_tabs)):
        notebook.select(index)
        tk_root.update_idletasks()
    assert actions == []


    buttons_by_tab = tuple(
        [widget for widget in tab_widgets(index) if isinstance(widget, ttk.Button)]
        for index in range(len(expected_tabs))
    )
    metadata_buttons = [button.cget("text") for button in buttons_by_tab[1]]
    assert metadata_buttons == ["Save Metadata Sources", "Restore Defaults", "Test", "Clear"]
    api_buttons = [button.cget("text") for button in buttons_by_tab[2]]
    assert api_buttons == ["Show", "Test Lookup", "Save", "Remove", "?"] * 3
    assert {button.cget("text") for button in buttons_by_tab[0]} >= {"Export APK", "Copy pairing code", "New pairing code", "Unpair device"}
    assert buttons_by_tab[3][0].cget("text") == "Back Up Now"
    assert buttons_by_tab[3][0].cget("style") == "Compact.Filter.Library.TButton"
    assert {button.cget("text") for button in buttons_by_tab[4]} >= {"Upload Background", "Save as New Template", "Discard Template", "Open Poster Folder"}
    assert next(button for button in buttons_by_tab[3] if button.cget("text") == "View Log").instate(("disabled",))
    assert next(button for button in buttons_by_tab[3] if button.cget("text") == "Clear Log…").instate(("disabled",))

    def invoke(tab_index, label):
        button = next(widget for widget in buttons_by_tab[tab_index] if widget.cget("text") == label)
        button.invoke()

    invoke(1, "Save Metadata Sources")
    invoke(1, "Restore Defaults")
    invoke(2, "Save")
    invoke(2, "Remove")
    invoke(2, "Test Lookup")
    invoke(2, "?")
    invoke(3, "Back Up Now")
    invoke(3, "Export to CSV…")
    invoke(3, "Verify Database")
    invoke(3, "Restore Backup…")
    invoke(3, "Undo Delete")
    invoke(3, "Clear Trash…")
    invoke(3, "Purge Data…")
    invoke(3, "Retry Recovery")
    invoke(3, "View Log")
    invoke(3, "Clear Log…")
    assert [action for action in actions if isinstance(action, str)] == [
        "_save_provider_settings", "_restore_provider_defaults", "_save_google_books_key",
        "_remove_google_books_key", "_test_google_books_lookup", "create_backup", "export_inventory_csv",
        "verify_database", "restore_backup", "restore_latest", "clear_trash", "purge_data",
        "retry_storage_recovery",
    ]
    assert ("help", "Google Books") in actions

    # Unsaved edits remain in the tab until a page refresh discards them.
    provider_var = harness._provider_variables["open_library"]
    saved_enabled = provider_var.get()
    provider_var.set(not saved_enabled)
    notebook.select(1)
    tk_root.update()
    notebook.select(2)
    tk_root.update()
    notebook.select(1)
    tk_root.update()
    assert provider_var.get() != saved_enabled
    status = harness._provider_config_status
    assert status.trace_info()
    harness.refresh_current()
    tk_root.update()
    assert not notebook.winfo_exists()
    assert not status.trace_info()
    assert harness.settings_notebook.index("current") == 0
    harness.settings_notebook.select(1)
    tk_root.update()
    assert harness._provider_variables["open_library"].get() == saved_enabled


def test_archive_org_diagnostic_reports_supported_fields_and_n_a_fields():
    descriptor = next(item for item in PROVIDER_REGISTRY if item.name == "Archive.org")
    assert descriptor.factory("").name == "Archive.org"
    assert descriptor.supported_fields == (
        "title", "author", "book_details", "publisher", "publication_year", "edition",
    )

    result = MetadataResult("Retrieved", {
        "title": "Nightfall", "author": "Isaac Asimov", "publisher": "Doubleday",
        "publication_year": 1991, "edition": "First edition",
        "book_details": "Useful synopsis text.",
    }, "Archive.org")
    statuses = diagnostic_field_statuses(result, descriptor.supported_fields)
    assert statuses["Title"] == statuses["Author"] == statuses["Publisher"] == "OK"
    assert statuses["Year"] == statuses["Edition"] == statuses["Book Details"] == "OK"
    assert statuses["Genre"] == statuses["Pages"] == statuses["SRP"] == "N/A"


def test_app_opens_diagnostic_with_existing_api_key_without_saving_settings(monkeypatch):
    calls = []
    subject = SimpleNamespace(_load_google_books_key=lambda: "existing-key")

    def fake_dialog(parent, *, google_books_api_key):
        calls.append((parent, google_books_api_key))
        return "dialog"

    monkeypatch.setattr(app_module, "MetadataProviderTestDialog", fake_dialog)

    result = BookLedgerApp.open_isbn_lookup_test(subject)

    assert result == "dialog"
    assert calls == [(subject, "existing-key")]


def test_google_books_test_lookup_does_not_save_the_draft_key(monkeypatch):
    calls = []
    result = SimpleNamespace(status="No data", failure_kind=None, error="must not surface")

    class Provider:
        def __init__(self, api_key):
            calls.append(("provider", api_key))

        def lookup(self, isbn):
            calls.append(("lookup", isbn))
            return result

    monkeypatch.setattr(app_module, "GoogleBooksProvider", Provider)
    monkeypatch.setattr(app_module.threading, "Thread", ImmediateThread)
    subject = SimpleNamespace(
        google_books_key_var=SimpleNamespace(get=lambda: "draft-key"),
        google_books_api_status=SimpleNamespace(set=lambda value: calls.append(("status", value))),
        _save_google_books_key=lambda: (_ for _ in ()).throw(AssertionError("test must not save credentials")),
        winfo_exists=lambda: True,
        after=lambda _delay, callback: callback(),
        _log_event=lambda *_args, **_kwargs: None,
    )

    BookLedgerApp._test_google_books_lookup(subject)

    assert ("provider", "draft-key") in calls
    assert ("lookup", "9780306406157") in calls
    assert any("metadata lookup succeeded" in value for kind, value in calls if kind == "status")
    assert all("must not surface" not in value for kind, value in calls if kind == "status")


def test_dialog_lists_registered_providers_even_when_normal_lookup_disables_them(dialog):
    assert tuple(dialog.provider_combo.cget("values")) == tuple(
        descriptor.name for descriptor in PROVIDER_REGISTRY
    )


def test_provider_change_clears_isbn_field_and_previous_results(dialog):
    dialog.isbn_var.set("9780553290998")
    dialog.overall_status_var.set("Completed")
    dialog.fetch_time_var.set("2.15 seconds")
    dialog._field_status_vars["Title"].set("OK")
    dialog.provider_var.set(dialog.provider_combo.cget("values")[1])

    dialog._provider_changed()

    assert dialog.isbn_var.get() == ""
    assert dialog.overall_status_var.get() == "Ready"
    assert dialog.fetch_time_var.get() == "—"
    assert all(var.get() == "—" for var in dialog._field_status_vars.values())


def test_empty_isbn_shows_validation_without_starting_a_worker(dialog, monkeypatch):
    DeferredThread.instances = []
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", DeferredThread)

    dialog._start_test()

    assert "Enter an ISBN" in dialog.validation_var.get()
    assert DeferredThread.instances == []
    assert dialog.overall_status_var.get() == "Ready"


def test_clear_resets_isbn_statuses_overall_status_and_fetch_time(dialog):
    dialog.isbn_var.set("9780553290998")
    dialog.overall_status_var.set("Partial data")
    dialog.fetch_time_var.set("4.22 seconds")
    for var in dialog._field_status_vars.values():
        var.set("No Data")

    dialog.clear()

    assert dialog.isbn_var.get() == ""
    assert dialog.overall_status_var.get() == "Ready"
    assert dialog.fetch_time_var.get() == "—"
    assert all(var.get() == "—" for var in dialog._field_status_vars.values())


def test_test_disables_controls_and_prevents_duplicate_return_submissions(dialog, monkeypatch):
    DeferredThread.instances = []
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", DeferredThread)
    dialog.isbn_var.set("9780553290998")

    dialog._start_test()
    dialog._start_test()

    assert dialog.overall_status_var.get() == "Retrieving data"
    assert dialog._block_enter_submission() == "break"
    assert len(DeferredThread.instances) == 1
    assert str(dialog.test_button.cget("state")) == "disabled"
    assert str(dialog.clear_button.cget("state")) == "disabled"
    assert str(dialog.close_button.cget("state")) == "disabled"
    assert str(dialog.isbn_entry.cget("state")) == "disabled"
    assert str(dialog.provider_combo.cget("state")) == "disabled"

    dialog._request_close()  # This is also the WM_DELETE_WINDOW handler.
    assert dialog.winfo_exists()


def test_timeout_reenables_dialog_and_ignores_late_worker_result(dialog, monkeypatch):
    monkeypatch.setattr(OpenLibraryProvider, "lookup", lambda self, isbn: MetadataResult(
        "Retrieved", {"title": "Late result"}, "Open Library"))
    DeferredThread.instances = []
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", DeferredThread)
    dialog.isbn_var.set("9780553290998")
    dialog._start_test()
    operation_id = dialog._operation_id
    descriptor = dialog._providers_by_name[dialog.provider_var.get()]

    dialog._finish_timeout(operation_id, descriptor)
    assert dialog._busy  # One short grace interval allows an adapter result at the deadline.
    dialog._finish_timeout(operation_id, descriptor)

    assert dialog.overall_status_var.get() == "Timeout"
    assert str(dialog.test_button.cget("state")) == "normal"
    assert str(dialog.close_button.cget("state")) == "normal"
    DeferredThread.instances[0].target()
    dialog._poll_worker_results()
    assert dialog.overall_status_var.get() == "Timeout"
    assert dialog._field_status_vars["Title"].get() != "OK"
    assert not dialog._busy


def test_adapter_network_result_at_deadline_is_not_replaced_by_generic_timeout(dialog, monkeypatch):
    def dns_failure(*_args, **_kwargs):
        raise urllib.error.URLError(socket.gaierror(11001, "getaddrinfo failed"))

    monkeypatch.setattr("bookledger.services.archive_org.urllib.request.urlopen", dns_failure)
    DeferredThread.instances = []
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", DeferredThread)
    archive = next(item for item in PROVIDER_REGISTRY if item.name == "Archive.org")
    dialog.provider_var.set(archive.name)
    dialog.isbn_var.set("9780553290998")
    dialog._start_test()
    operation_id = dialog._operation_id
    descriptor = dialog._providers_by_name[archive.name]

    dialog._finish_timeout(operation_id, descriptor)
    DeferredThread.instances[0].target()
    dialog._poll_worker_results()

    assert dialog.overall_status_var.get() == "Network error"
    assert dialog.validation_var.get() == "Network error: DNS lookup failed."
    assert not dialog._busy


@pytest.mark.parametrize(
    ("isbn", "title", "description", "expected_status"),
    [
        ("9780385504201", "The Da Vinci Code", "A thriller about a historical mystery. " * 4, "Partial data"),
        ("9780199558292", None, None, "ISBN not found"),
        ("9780553290998", "Nightfall", "A story by Isaac Asimov. " * 5, "Partial data"),
    ],
)
def test_standalone_archive_diagnostic_runs_the_registered_adapter_for_reproduction_isbns(
    dialog, monkeypatch, isbn, title, description, expected_status
):
    def request(_provider, _url):
        if title is None:
            return {"response": {"docs": []}}
        return {"response": {"docs": [{
            "identifier": isbn[-4:], "title": title, "creator": "Test Author",
            "description": description,
        }]}}

    monkeypatch.setattr(ArchiveOrgProvider, "_request_json", request)
    archive = next(item for item in PROVIDER_REGISTRY if item.name == "Archive.org")
    dialog.provider_var.set(archive.name)
    dialog.isbn_var.set(isbn)
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", ImmediateThread)

    dialog._start_test()
    dialog._poll_worker_results()

    assert dialog.overall_status_var.get() == expected_status
    if title:
        assert dialog._field_status_vars["Title"].get() == "OK"
    else:
        assert dialog._field_status_vars["Title"].get() == "No Data"


def test_close_button_closes_dialog_when_idle(dialog):
    dialog.close_button.invoke()
    assert not dialog.winfo_exists()


def test_display_fields_use_canonical_contract_names():
    assert FIELD_DEFINITIONS == (
        ("Title", "title"),
        ("Author", "author"),
        ("ISBN", "isbn"),
        ("Genre", "genre"),
        ("Publisher", "publisher"),
        ("Year", "publication_year"),
        ("Edition", "edition"),
        ("Pages", "page_count"),
        ("SRP", "srp"),
        ("Book Details", "book_details"),
    )


def test_field_statuses_distinguish_returned_missing_and_unsupported_fields():
    result = MetadataResult("Retrieved", {
        "title": "A Title", "author": "  ", "page_count": 0, "book_details": "Summary",
    })

    statuses = diagnostic_field_statuses(result, {"title", "author", "page_count", "book_details"})

    assert statuses == {
        "Title": "OK", "Author": "No Data", "ISBN": "N/A", "Genre": "N/A", "Publisher": "N/A",
        "Year": "N/A", "Edition": "N/A", "Pages": "OK", "SRP": "N/A",
        "Book Details": "OK",
    }
    assert "A Title" not in statuses.values()
    assert FIELD_COLORS["OK"] != FIELD_COLORS["No Data"]
    assert FIELD_COLORS["N/A"] == FIELD_COLORS["No Data"]


@pytest.mark.parametrize(
    ("kind", "expected"),
    [
        ("authentication", "Authentication required or failed"),
        ("authorization", "Access denied"),
        ("quota", "Quota exhausted"),
        ("rate_limit", "Rate limited"),
    ],
)
def test_diagnostics_present_safe_credential_quota_and_rate_limit_outcomes(kind, expected):
    result = MetadataResult("Lookup failed", {}, "Provider", "safe classified error", kind)
    assert diagnostic_overall_status(result, ()) == expected
    assert diagnostic_result_detail(result) != "safe classified error"


@pytest.mark.parametrize(
    ("result", "capabilities", "expected"),
    [
        (MetadataResult("Retrieved", {"title": "X", "author": "Y"}), {"title", "author"}, "Completed"),
        (MetadataResult("Retrieved", {"title": "X"}), {"title", "author"}, "Partial data"),
        (MetadataResult("No data", {}, record_found=True), {"title"}, "Matching record · no usable metadata"),
        (MetadataResult("No data", {}, record_found=False), {"title"}, "ISBN not found"),
        (MetadataResult("Lookup failed", {}, failure_kind="timeout"), {"title"}, "Timeout"),
        (MetadataResult("Lookup failed", {}, failure_kind="provider"), {"title"}, "HTTP error"),
        (MetadataResult("Lookup failed", {}, failure_kind="network"), {"title"}, "Network error"),
        (MetadataResult("Lookup failed", {}, failure_kind="unexpected"), {"title"}, "Invalid response"),
        (MetadataResult("No data", {}, failure_kind="unverified"), {"title"}, "ISBN unconfirmed"),
    ],
)
def test_overall_statuses_follow_the_approved_result_categories(result, capabilities, expected):
    assert diagnostic_overall_status(result, capabilities) == expected


def test_only_selected_registered_adapter_runs_and_its_instance_gets_five_second_budget(dialog, monkeypatch):
    calls = []
    factories = []

    class StubProvider:
        timeout = 2.5

        def lookup(self, _isbn):
            calls.append("lookup")
            return MetadataResult("Retrieved", {"title": "Secret title"}, "Open Library")

    def selected_factory(_api_key):
        provider = StubProvider()
        factories.append(provider)
        return provider

    selected = PROVIDER_REGISTRY[0]
    descriptors = (replace(selected, factory=selected_factory), *PROVIDER_REGISTRY[1:])
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", ImmediateThread)
    dialog._providers = tuple(descriptors)
    dialog._providers_by_name = {item.name: item for item in descriptors}
    dialog.provider_combo.configure(values=tuple(item.name for item in descriptors))
    dialog.provider_var.set(selected.name)
    dialog.isbn_var.set("9780553290998")

    dialog._start_test()
    dialog._poll_worker_results()

    assert calls == ["lookup"]
    assert len(factories) == 1
    assert factories[0].timeout == DIAGNOSTIC_TIMEOUT_SECONDS
    assert StubProvider.timeout == 2.5
    assert dialog.overall_status_var.get() == "Partial data"
    assert "Secret title" not in [var.get() for var in dialog._field_status_vars.values()]
    assert dialog._field_status_vars["Title"].get() == "OK"
    assert str(dialog.test_button.cget("state")) == "normal"
    assert re.fullmatch(r"\d+\.\d{2} seconds", dialog.fetch_time_var.get())


@pytest.mark.parametrize(
    ("failure_kind", "expected"),
    [("provider", "HTTP error"), ("unexpected", "Invalid response"), ("timeout", "Timeout")],
)
def test_provider_failures_leave_ui_recoverable(dialog, monkeypatch, failure_kind, expected):
    class FailingProvider:
        timeout = 5.0

        def lookup(self, _isbn):
            return MetadataResult("Lookup failed", {}, "Open Library", failure_kind=failure_kind)

    base = PROVIDER_REGISTRY[0]
    descriptor = replace(base, factory=lambda _key: FailingProvider())
    dialog._providers = (descriptor,)
    dialog._providers_by_name = {descriptor.name: descriptor}
    dialog.provider_combo.configure(values=(descriptor.name,))
    dialog.provider_var.set(descriptor.name)
    dialog.isbn_var.set("9780553290998")
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", ImmediateThread)

    dialog._start_test()
    dialog._poll_worker_results()

    assert dialog.overall_status_var.get() == expected
    assert str(dialog.test_button.cget("state")) == "normal"
    assert str(dialog.isbn_entry.cget("state")) == "normal"
    assert str(dialog.clear_button.cget("state")) == "normal"
    assert not dialog._busy
    assert dialog.validation_var.get()
    assert dialog._field_status_vars["Title"].get() != "OK"


def test_elapsed_time_threshold_and_display_format():
    assert elapsed_color(3.0) == TIME_FAST_COLOR
    assert elapsed_color(3.001) == TIME_SLOW_COLOR


def test_fetch_time_uses_two_decimals_and_applies_the_three_second_color_boundary(dialog, monkeypatch):
    monkeypatch.setattr("bookledger.ui.provider_diagnostic.threading.Thread", DeferredThread)
    dialog.isbn_var.set("9780553290998")
    dialog._start_test()
    descriptor = dialog._providers_by_name[dialog.provider_var.get()]
    result = MetadataResult("Retrieved", {field: "value" for field in descriptor.supported_fields})

    dialog._finish_result(dialog._operation_id, descriptor, result, 3.0)

    assert dialog.fetch_time_var.get() == "3.00 seconds"
    assert str(dialog.fetch_time_label.cget("foreground")) == TIME_FAST_COLOR

    dialog._start_test()
    dialog._finish_result(dialog._operation_id, descriptor, result, 3.001)
    assert dialog.fetch_time_var.get() == "3.00 seconds"
    assert str(dialog.fetch_time_label.cget("foreground")) == TIME_SLOW_COLOR


def test_diagnostic_timeout_setting_does_not_mutate_provider_class():
    assert DIAGNOSTIC_TIMEOUT_SECONDS == 5.0
    assert DIAGNOSTIC_TIMEOUT_GRACE_MS == 50
    assert PROVIDER_REGISTRY[0].factory("").timeout == 5


def test_diagnostic_reason_classifies_dns_without_exposing_raw_exception():
    result = MetadataResult(
        "Lookup failed", {}, "Archive.org", "[Errno 11001] getaddrinfo failed", "network"
    )
    assert diagnostic_result_detail(result) == "Network error: DNS lookup failed."
    assert "getaddrinfo" not in diagnostic_result_detail(result)
