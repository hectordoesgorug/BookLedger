from __future__ import annotations

import time
import threading
import tkinter as tk
from queue import Empty, SimpleQueue
from tkinter import ttk

from bookledger.provider_registry import PROVIDER_REGISTRY
from bookledger.resources import apply_application_icon
from bookledger.services.metadata_contract import MetadataResult, failure_kind
from bookledger.ui.dialogs import theme_popup, wrap_to_width
from bookledger.ui.pages import scrolling_body
from bookledger.ui.status_colors import ERROR_COLOR, NEUTRAL_COLOR, SUCCESS_COLOR, status_color_for_theme, status_message_color


DIAGNOSTIC_TIMEOUT_SECONDS = 5.0
# Give the worker one UI poll interval to publish the adapter's own timeout or
# network result at the boundary of its five-second request budget.
DIAGNOSTIC_TIMEOUT_GRACE_MS = 50
FIELD_DEFINITIONS = (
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
FIELD_COLORS = {"OK": SUCCESS_COLOR, "No Data": NEUTRAL_COLOR, "N/A": NEUTRAL_COLOR, "—": NEUTRAL_COLOR}
TIME_FAST_COLOR = SUCCESS_COLOR
TIME_SLOW_COLOR = ERROR_COLOR


def diagnostic_field_statuses(result: MetadataResult, supported_fields) -> dict[str, str]:
    supported_fields = frozenset(supported_fields)
    statuses = {}
    for label, field in FIELD_DEFINITIONS:
        if field not in supported_fields:
            statuses[label] = "N/A"
        elif _has_field_value(result.values.get(field)):
            statuses[label] = "OK"
        else:
            statuses[label] = "No Data"
    return statuses


def _has_field_value(value) -> bool:
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def diagnostic_overall_status(result: MetadataResult, supported_fields) -> str:
    if result.failure_kind == "timeout":
        return "Timeout"
    if result.failure_kind == "authentication":
        return "Authentication required or failed"
    if result.failure_kind == "authorization":
        return "Access denied"
    if result.failure_kind == "quota":
        return "Quota exhausted"
    if result.failure_kind == "rate_limit":
        return "Rate limited"
    if result.failure_kind == "provider":
        return "HTTP error"
    if result.failure_kind == "network":
        return "Network error"
    if result.failure_kind == "unexpected":
        return "Invalid response"
    if result.failure_kind == "unverified":
        return "ISBN unconfirmed"
    if result.failure_kind == "unavailable":
        return "Provider unavailable"
    if result.status == "No data" and result.record_found is False:
        return "ISBN not found"
    if result.status == "No data" and result.record_found is True and not result.values:
        return "Matching record · no usable metadata"
    if result.status == "Retrieved" or result.values:
        supported_fields = frozenset(supported_fields)
        if all(_has_field_value(result.values.get(field)) for field in supported_fields):
            return "Completed"
        return "Partial data"
    return "Lookup error"


def diagnostic_result_detail(result: MetadataResult) -> str:
    """Return a safe, concise reason without exposing raw provider exceptions."""
    if result.failure_kind == "timeout":
        if result.error and "diagnostic lookup timed out" in result.error.casefold():
            return "The diagnostic deadline expired before the provider returned a result."
        return f"The provider exceeded its {DIAGNOSTIC_TIMEOUT_SECONDS:g}-second lookup budget."
    if result.failure_kind == "authentication":
        return result.error if result.error in {"Bigbook API key is required.", "Hardcover API token is required.", "Hardcover invalid or expired token."} else "The provider requires a valid API credential."
    if result.failure_kind == "authorization":
        return "The provider denied access to this request."
    if result.failure_kind == "quota":
        return "Bigbook's daily request quota is exhausted."
    if result.failure_kind == "rate_limit":
        return "The provider rate limit was reached. Try again later."
    if result.failure_kind == "provider":
        return "The provider returned an HTTP error."
    if result.failure_kind == "network":
        error = (result.error or "").casefold()
        if "getaddrinfo" in error or "name resolution" in error or "name or service not known" in error:
            return "Network error: DNS lookup failed."
        if "connection refused" in error:
            return "Network error: the provider refused the connection."
        return "Network error: unable to connect to the provider."
    if result.failure_kind == "unexpected":
        return "The provider returned an invalid response."
    if result.failure_kind == "unverified":
        return "Search results were found, but none could be verified against this ISBN."
    if result.status == "No data" and result.record_found is True and not result.values:
        return "A matching record was found, but it contained no usable supported metadata."
    return ""


def elapsed_color(elapsed_seconds: float) -> str:
    return TIME_FAST_COLOR if elapsed_seconds <= 3.0 else TIME_SLOW_COLOR


class _MetadataProviderTestView:
    """Shared UI and behavior for embedded and standalone diagnostic views."""

    def _initialize_test_view(self, parent, *, google_books_api_key="", credentials=None, providers=None, embedded=False):
        self._embedded = embedded
        self._status_theme = ttk.Style(parent).theme_use()
        self._providers = tuple(
            descriptor for descriptor in (providers if providers is not None else PROVIDER_REGISTRY)
        )
        self._providers_by_name = {descriptor.name: descriptor for descriptor in self._providers}
        self._api_credentials = dict(credentials or {})
        if google_books_api_key:
            self._api_credentials.setdefault("google_books", google_books_api_key)
        self._operation_id = 0
        self._busy = False
        self._destroyed = False
        self._started_at = None
        self._timeout_after_id = None
        self._timeout_grace_used = False
        self._poll_after_id = None
        self._ui_queue = SimpleQueue()
        self._field_status_vars: dict[str, tk.StringVar] = {}
        self._field_status_labels = {}

        self.isbn_var = tk.StringVar(value="")
        self.provider_var = tk.StringVar(value=self._providers[0].name if self._providers else "")
        self.overall_status_var = tk.StringVar(value="Ready")
        self.fetch_time_var = tk.StringVar(value="—")
        self.validation_var = tk.StringVar(value="")
        self._build()
        self.bind("<Return>", self._block_enter_submission)
        self.bind("<KP_Enter>", self._block_enter_submission)
        self.bind("<Destroy>", self._on_destroy, add="+")
        self._poll_after_id = self.after(40, self._poll_worker_results)

    def _refresh_colors(self, _event):
        theme = ttk.Style(self).theme_use()
        if theme == self._status_theme:
            return
        palette = {self._color(c): status_color_for_theme(c, theme)
                   for c in (SUCCESS_COLOR, ERROR_COLOR, NEUTRAL_COLOR)}
        for label in (self.validation_label, self.overall_status_label, self.fetch_time_label,
                      *self._field_status_labels.values()):
            color = str(label.cget("foreground"))
            label.configure(foreground=palette.get(color, color))
        self._status_theme = theme

    def _color(self, color):
        return status_color_for_theme(color, self._status_theme)

    def _build(self):
        if self._embedded:
            self.configure(style="Card.TFrame")
            frame = ttk.Frame(self, style="Card.TFrame")
        else:
            body = scrolling_body(self, getattr(self.master, "_mousewheel_router", None))
            frame = ttk.Frame(body, style="LibraryPanel.TFrame", padding=12)
            ttk.Label(frame, text="ISBN Lookup Test", style="Dialog.TLabel").grid(
                row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        frame.pack(fill="both", expand=True, padx=0 if self._embedded else 8, pady=0 if self._embedded else 8)
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, style="Intake.TLabel", text="Provider").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=4)
        self.provider_combo = ttk.Combobox(
            frame,
            textvariable=self.provider_var,
            values=tuple(descriptor.name for descriptor in self._providers),
            state="readonly",
        )
        self.provider_combo.grid(row=1, column=1, sticky="ew", pady=4)
        self.provider_combo.bind("<<ComboboxSelected>>", self._provider_changed)

        ttk.Label(frame, style="Intake.TLabel", text="ISBN").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=4)
        self.isbn_entry = ttk.Entry(frame, textvariable=self.isbn_var)
        self.isbn_entry.grid(row=2, column=1, sticky="ew", pady=4)
        self.isbn_entry.bind("<KeyRelease>", lambda _event: self.validation_var.set(""))

        self.validation_label = ttk.Label(frame, style="Intake.TLabel", textvariable=self.validation_var, foreground=self._color(ERROR_COLOR))
        self.validation_label.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 4))

        fields = ttk.Frame(frame, style="Summary.TFrame", padding=(10, 6))
        fields.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        fields.columnconfigure(1, weight=1)
        ttk.Label(fields, text="Field Results", style="Counter.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 3))
        for row, (label, _field) in enumerate(FIELD_DEFINITIONS, start=1):
            ttk.Label(fields, style="Intake.TLabel", text=label).grid(row=row, column=0, sticky="w", padx=(0, 20), pady=1)
            status_var = tk.StringVar(value="—")
            status_label = ttk.Label(fields, style="Intake.TLabel", textvariable=status_var, foreground=self._color(FIELD_COLORS["—"]))
            status_label.grid(row=row, column=1, sticky="e", pady=1)
            self._field_status_vars[label] = status_var
            self._field_status_labels[label] = status_label

        summary = ttk.Frame(frame, style="Card.TFrame")
        summary.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        summary.columnconfigure(1, weight=1)
        ttk.Label(summary, style="Intake.TLabel", text="Overall Status").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=3)
        self.overall_status_label = ttk.Label(summary, style="Intake.TLabel", textvariable=self.overall_status_var)
        self.overall_status_label.grid(row=0, column=1, sticky="ew", pady=3)
        self.overall_status_var.trace_add(
            "write",
            lambda *_args: self.overall_status_label.configure(
                foreground=self._color(status_message_color(self.overall_status_var.get()))
            ),
        )
        self.overall_status_label.configure(foreground=self._color(status_message_color(self.overall_status_var.get())))
        ttk.Label(summary, style="Intake.TLabel", text="Fetch Time").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=3)
        self.fetch_time_label = ttk.Label(summary, style="Intake.TLabel", textvariable=self.fetch_time_var, foreground=self._color(NEUTRAL_COLOR))
        self.fetch_time_label.grid(row=1, column=1, sticky="w", pady=3)

        controls = ttk.Frame(frame, style="Card.TFrame")
        controls.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        self.test_button = ttk.Button(controls, text="Test", command=self._start_test)
        self.test_button.pack(side="left")
        self.clear_button = ttk.Button(controls, text="Clear", command=self.clear)
        self.clear_button.pack(side="left", padx=(8, 0))
        self.close_button = None
        self.validation_label.configure(wraplength=215)
        self.overall_status_label.configure(wraplength=125)
        wrap_to_width(self.validation_label)
        wrap_to_width(self.overall_status_label)
        self.bind("<<ThemeChanged>>", self._refresh_colors, add="+")
        self.provider_combo.configure(style="Library.TCombobox", width=15)
        theme_popup(self.provider_combo)
        self.isbn_entry.configure(style="Search.TEntry", width=14)
        self.test_button.configure(style="Intake.LibraryPrimary.TButton")
        self.clear_button.configure(style="Filter.Library.TButton")
        if not self._embedded:
            self.close_button = ttk.Button(controls, text="Close", style="Filter.Library.TButton",
                                           command=self._request_close)
            self.close_button.pack(side="right")

    def _block_enter_submission(self, _event=None):
        # Tests are started only by the explicit button, preventing duplicate
        # submissions from Return bindings while a lookup is already running.
        return "break"

    def _provider_changed(self, _event=None):
        if not self._busy:
            self._reset_results(clear_isbn=True)

    def _reset_results(self, *, clear_isbn: bool):
        if clear_isbn:
            self.isbn_var.set("")
        self.validation_var.set("")
        self.validation_label.configure(foreground=self._color(ERROR_COLOR))
        self.overall_status_var.set("Ready")
        self.fetch_time_var.set("—")
        self.fetch_time_label.configure(foreground=self._color(NEUTRAL_COLOR))
        for label, status_var in self._field_status_vars.items():
            status_var.set("—")
            self._field_status_labels[label].configure(foreground=self._color(FIELD_COLORS["—"]))

    def clear(self):
        if self._busy:
            return
        self._reset_results(clear_isbn=True)

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.test_button.configure(state="disabled" if busy else "normal")
        self.clear_button.configure(state="disabled" if busy else "normal")
        if self.close_button is not None:
            self.close_button.configure(state="disabled" if busy else "normal")
        self.isbn_entry.configure(state="disabled" if busy else "normal")
        self.provider_combo.configure(state="disabled" if busy else "readonly")

    def _start_test(self):
        if self._busy or self._destroyed:
            return
        isbn = self.isbn_var.get().strip()
        if not isbn:
            self.validation_var.set("Enter an ISBN before starting the test.")
            self.isbn_entry.focus_set()
            return
        descriptor = self._providers_by_name.get(self.provider_var.get())
        if descriptor is None:
            self.validation_var.set("Select a metadata provider.")
            return
        if not descriptor.implemented:
            result = MetadataResult("Lookup failed", {}, descriptor.name, "Provider is not implemented", "unexpected")
            statuses = diagnostic_field_statuses(result, descriptor.supported_fields)
            for label, status in statuses.items():
                self._field_status_vars[label].set(status)
                self._field_status_labels[label].configure(foreground=self._color(FIELD_COLORS[status]))
            self.overall_status_var.set("Lookup error")
            self.fetch_time_var.set("0.00 seconds")
            self.fetch_time_label.configure(foreground=self._color(elapsed_color(0.0)))
            return

        self._operation_id += 1
        operation_id = self._operation_id
        self._started_at = time.monotonic()
        self._timeout_grace_used = False
        self.validation_var.set("")
        self.overall_status_var.set("Retrieving data")
        self.fetch_time_var.set("—")
        self.fetch_time_label.configure(foreground=self._color(NEUTRAL_COLOR))
        for label, status_var in self._field_status_vars.items():
            status_var.set("—")
            self._field_status_labels[label].configure(foreground=self._color(FIELD_COLORS["—"]))
        self._set_busy(True)
        self._timeout_after_id = self.after(
            int(DIAGNOSTIC_TIMEOUT_SECONDS * 1000),
            lambda: self._finish_timeout(operation_id, descriptor),
        )

        started_at = self._started_at
        api_credentials = dict(self._api_credentials)

        def work():
            try:
                provider = descriptor.factory(api_credentials.get(descriptor.id, ""))
                # Providers are freshly instantiated, so the diagnostic's
                # budget cannot mutate normal intake or another lookup.
                provider.timeout = DIAGNOSTIC_TIMEOUT_SECONDS
                result = provider.lookup(isbn)
                if not isinstance(result, MetadataResult):
                    raise TypeError("Provider returned an unexpected result")
                if not isinstance(result.values, dict):
                    raise TypeError("Provider returned an invalid metadata mapping")
            except Exception as exc:
                result = MetadataResult(
                    "Lookup failed", {}, descriptor.name, str(exc), failure_kind(exc)
                )
            elapsed = max(time.monotonic() - started_at, 0.0)
            self._ui_queue.put((operation_id, descriptor, result, elapsed))

        try:
            threading.Thread(target=work, name="BookLedgerProviderDiagnostic", daemon=True).start()
        except Exception as exc:
            elapsed = max(time.monotonic() - started_at, 0.0)
            result = MetadataResult("Lookup failed", {}, descriptor.name, str(exc), failure_kind(exc))
            self._finish_result(operation_id, descriptor, result, elapsed)

    def _poll_worker_results(self):
        if self._destroyed:
            return
        self._drain_worker_results()
        try:
            self._poll_after_id = self.after(40, self._poll_worker_results)
        except tk.TclError:
            self._destroyed = True

    def _drain_worker_results(self):
        try:
            while True:
                operation_id, descriptor, result, elapsed = self._ui_queue.get_nowait()
                self._finish_result(operation_id, descriptor, result, elapsed)
        except Empty:
            pass
        except tk.TclError:
            self._destroyed = True

    def _cancel_timeout(self):
        if self._timeout_after_id is not None:
            try:
                self.after_cancel(self._timeout_after_id)
            except tk.TclError:
                pass
            self._timeout_after_id = None

    def _finish_timeout(self, operation_id, descriptor):
        if self._destroyed or not self._busy or operation_id != self._operation_id:
            return
        # If the UI event loop was busy near the deadline, process any worker
        # result already waiting before declaring the operation timed out.
        self._drain_worker_results()
        if self._destroyed or not self._busy or operation_id != self._operation_id:
            return
        if not self._timeout_grace_used:
            self._timeout_grace_used = True
            try:
                self._timeout_after_id = self.after(
                    DIAGNOSTIC_TIMEOUT_GRACE_MS,
                    lambda: self._finish_timeout(operation_id, descriptor),
                )
                return
            except tk.TclError:
                self._destroyed = True
                return
        elapsed = max(time.monotonic() - self._started_at, DIAGNOSTIC_TIMEOUT_SECONDS)
        result = MetadataResult("Lookup failed", {}, descriptor.name, "Diagnostic lookup timed out", "timeout")
        self._finish_result(operation_id, descriptor, result, elapsed)

    def _finish_result(self, operation_id, descriptor, result, elapsed):
        if self._destroyed or not self._busy or operation_id != self._operation_id:
            return
        self._cancel_timeout()
        supported_fields = frozenset(descriptor.supported_fields)
        statuses = diagnostic_field_statuses(result, supported_fields)
        for label, status in statuses.items():
            self._field_status_vars[label].set(status)
            self._field_status_labels[label].configure(foreground=self._color(FIELD_COLORS[status]))
        self.overall_status_var.set(diagnostic_overall_status(result, supported_fields))
        detail = diagnostic_result_detail(result)
        self.validation_var.set(detail)
        self.validation_label.configure(
            foreground=self._color(ERROR_COLOR)
            if result.failure_kind in {"timeout", "provider", "network", "unexpected", "authentication", "authorization", "quota", "rate_limit"}
            else self._color(NEUTRAL_COLOR)
        )
        self.fetch_time_var.set(f"{elapsed:.2f} seconds")
        self.fetch_time_label.configure(foreground=self._color(elapsed_color(elapsed)))
        self._set_busy(False)

    def _request_close(self):
        if not self._busy and not self._destroyed:
            if self._embedded:
                self.clear()
            else:
                self.destroy()

    def _on_destroy(self, event):
        if event.widget is not self:
            return
        self._destroyed = True
        self._operation_id += 1
        self._cancel_timeout()
        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
            self._poll_after_id = None


class MetadataProviderTestPanel(ttk.Frame, _MetadataProviderTestView):
    """Embedded ISBN lookup diagnostic that never saves or merges a book."""

    def __init__(self, parent, *, google_books_api_key: str = "", credentials=None, providers=None):
        ttk.Frame.__init__(self, parent)
        self._initialize_test_view(
            parent,
            google_books_api_key=google_books_api_key,
            credentials=credentials,
            providers=providers,
            embedded=True,
        )


class MetadataProviderTestDialog(tk.Toplevel, _MetadataProviderTestView):
    """Standalone wrapper retained for existing callers of the diagnostic."""

    def __init__(self, parent, *, google_books_api_key: str = "", credentials=None, providers=None):
        tk.Toplevel.__init__(self, parent)
        apply_application_icon(self)
        self.title("ISBN Lookup Test")
        self.geometry("500x560")
        self.minsize(420, 500)
        self.transient(parent)
        self.grab_set()
        self._initialize_test_view(
            parent,
            google_books_api_key=google_books_api_key,
            credentials=credentials,
            providers=providers,
            embedded=False,
        )
        self.protocol("WM_DELETE_WINDOW", self._request_close)
