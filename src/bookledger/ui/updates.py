"""Explicit update checks with all Tk access confined to the UI thread."""

from pathlib import Path
from queue import Empty, SimpleQueue
import threading
import tkinter as tk
from tkinter import ttk
import webbrowser

from bookledger import __version__
from bookledger.ui.pages import responsive_row, scrolling_body
from bookledger.ui.status_colors import ERROR_COLOR, SUCCESS_COLOR, WARNING_COLOR, status_color_for_theme
from bookledger.services.update_download import DownloadCancelled, download_update, update_staging_directory
from bookledger.services.updates import UpdateResult, check_for_updates, desktop_package


def manual_update_instructions(package: str) -> str:
    package_files = (
        "3. Copy BookLedger.exe and the complete _internal folder together from Fallback/ into the existing app folder.\n"
        if package == "Fallback"
        else "3. Copy BookLedger.exe from BookLedger/ into the existing app folder.\n"
    )
    return (
        "1. Back up the library, then close BookLedger.\n"
        "2. Extract this ZIP into a new, empty folder.\n"
        f"{package_files}"
        "4. Keep data/, backups/, config.json, photos, posters and custom files in place, then relaunch.\n"
        "Do not extract the whole ZIP over a populated app folder. BookLedger cannot recover a failed manual replacement."
    )


class UpdatePage(ttk.Frame):
    def __init__(self, parent, *, checker=check_for_updates, package=None, downloader=download_update, staging=None):
        super().__init__(parent, style="Workspace.TFrame")
        self._checker = checker
        self._downloader = downloader
        self._staging = staging
        self._package = package if package is not None else desktop_package()
        self._results = SimpleQueue()
        self._poll_id = None
        self._busy = False
        self._download_cancel = None
        self._download_poll_id = None
        self._download_events = SimpleQueue()
        self._current_result = None
        self._verified_path = None
        self._release_url = None
        self.state_text = tk.StringVar()
        self.versions = tk.StringVar(value=f"Installed: {__version__}    Available: checking…")
        self.message = tk.StringVar()
        self.download_status = tk.StringVar()
        body = scrolling_body(self, getattr(self.winfo_toplevel(), "_mousewheel_router", None), fill_height=True)
        panel = ttk.Frame(body, style="LibraryPanel.TFrame", padding=16)
        body.columnconfigure(0, weight=1)
        panel.grid(row=0, column=0, sticky="nsew")
        style = ttk.Style(self)
        note_foreground = style.lookup("Intake.TLabel", "foreground") or "black"
        self.status_heading = ttk.Label(panel, textvariable=self.state_text, style="DashboardHeading.TLabel")
        self.status_heading.pack(anchor="w")

        def color_heading(*_args):
            color = {"Up to Date": SUCCESS_COLOR, "Verified Download": SUCCESS_COLOR,
                     "Unable to Check": ERROR_COLOR, "Failed": ERROR_COLOR,
                     "Unsupported Update": WARNING_COLOR, "Canceled": WARNING_COLOR}.get(
                         self.state_text.get(), style.lookup("Metric.TLabel", "foreground") or note_foreground)
            self.status_heading.configure(foreground=status_color_for_theme(color, style.theme_use()))

        self.state_text.trace_add("write", color_heading)
        ttk.Label(panel, textvariable=self.versions, style="Card.TLabel").pack(anchor="w", pady=6)
        message = ttk.Label(panel, textvariable=self.message, style="Intake.TLabel")
        message.pack(fill="x", pady=(0, 8))
        notes_panel = ttk.Frame(panel, style="Card.TFrame")
        notes_panel.pack(fill="both", expand=True, pady=(12, 0))
        ttk.Label(notes_panel, text="Release notes", style="Card.TLabel").pack(anchor="w", pady=(0, 6))
        self.notes = tk.Text(
            notes_panel,
            wrap="word",
            height=8,
            state="disabled",
            background=style.lookup("Card.TFrame", "background") or "white",
            font=("Segoe UI", 10), relief="flat", borderwidth=0, highlightthickness=0,
            foreground=note_foreground,
            insertbackground=note_foreground,
        )
        scroll = ttk.Scrollbar(notes_panel, command=self.notes.yview)
        self.notes.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.notes.pack(fill="both", expand=True)
        self.download_status_label = ttk.Label(panel, textvariable=self.download_status, style="Intake.TLabel")

        def wrap(event):
            for label in (message, self.download_status_label):
                label.configure(wraplength=max(100, event.width - 36))

        panel.bind("<Configure>", wrap)
        self.download_progress = ttk.Progressbar(panel, mode="determinate", maximum=100)
        actions = ttk.Frame(panel, style="Card.TFrame")
        actions.pack(fill="x", side="bottom", pady=(10, 0))
        self.retry = ttk.Button(actions, style="Intake.LibraryPrimary.TButton", text="Check Again", command=self.start)
        self.release = ttk.Button(actions, style="Filter.Library.TButton", text="Open Release Page", command=self._open_release, state="disabled")
        self.download = ttk.Button(actions, style="Filter.Library.TButton", text="Download & Verify", command=self._download, state="disabled")
        self.cancel_download = ttk.Button(actions, style="Filter.Library.TButton", text="Cancel Download", command=self._cancel_download, state="disabled")
        self.open_download_folder = ttk.Button(actions, style="Filter.Library.TButton", text="Open Download Folder", command=self._open_download_folder, state="disabled")
        responsive_row(actions, (self.retry, self.release, self.download, self.cancel_download,
                                 self.open_download_folder), (5, 3, 2, 1))
        self.start()

    def start(self):
        if self._busy:
            return
        self._busy = True
        self._release_url = None
        self._current_result = None
        self._verified_path = None
        self.download.configure(state="disabled")
        self.open_download_folder.configure(state="disabled")
        self.download_status.set("")
        self.download_status_label.pack_forget()
        self.download_progress.pack_forget()
        self.state_text.set("Checking…")
        self.versions.set(f"Installed: {__version__}    Available: checking…")
        self.message.set("Contacting the official BookLedger GitHub release service…")
        self.retry.configure(state="disabled")
        self.release.configure(state="disabled")
        results, checker, package = self._results, self._checker, self._package

        def work():
            try:
                result = checker(__version__, package)
            except Exception:
                result = UpdateResult("Unable to Check", __version__, message="The release check could not finish. Try again.")
            results.put(result)

        threading.Thread(target=work, daemon=True).start()
        self._poll_id = self.after(50, self._poll)

    def _poll(self):
        self._poll_id = None
        try:
            result = self._results.get_nowait()
        except Empty:
            self._poll_id = self.after(50, self._poll)
            return
        self._busy = False
        self.state_text.set(result.state)
        self.versions.set(f"Installed: {result.installed}    Available: {result.available or 'unknown'}")
        self.message.set(result.message)
        self.notes.configure(state="normal")
        self.notes.delete("1.0", "end")
        self.notes.insert("1.0", result.notes or "No release notes available.")
        self.notes.configure(state="disabled")
        self._release_url = result.release_url
        self._current_result = result
        self.retry.configure(state="normal")
        self.release.configure(state="normal" if self._release_url else "disabled")
        self.download.configure(state="normal" if self._package in {"Portable", "Fallback"} and result.state == "Update Available" and result.asset_name else "disabled")
        if self._package in {"Portable", "Fallback"} and result.state == "Update Available" and result.asset_name:
            self.download_status.set(f"{result.asset_name} · {result.asset_size:,} bytes")
            self.download_status_label.pack(fill="x", pady=(8, 0), before=self.notes.master)

    def _download(self):
        result = self._current_result
        if self._download_cancel is not None or result is None or str(self.download.cget("state")) != "normal":
            return
        cancel = threading.Event()
        self._download_cancel = cancel
        self._verified_path = None
        self.download.configure(state="disabled")
        self.cancel_download.configure(state="normal")
        self.retry.configure(state="disabled")
        self.download_status_label.pack(fill="x", pady=(8, 0), before=self.notes.master)
        self.download_progress.pack(fill="x", pady=(4, 0), before=self.notes.master)
        self.download_status.set(f"Downloading {result.asset_name}…")
        self.download_progress.configure(value=0, maximum=result.asset_size or 100)
        events, downloader, staging = self._download_events, self._downloader, self._staging

        def work():
            try:
                path = downloader(result, cancel, staging=staging, progress=lambda state, done, total: events.put(("progress", state, done, total)))
                events.put(("verified", path))
            except DownloadCancelled:
                events.put(("canceled",))
            except Exception as exc:
                events.put(("failed", str(exc)))

        threading.Thread(target=work, daemon=True).start()
        self._download_poll_id = self.after(50, self._poll_download)

    def _poll_download(self):
        self._download_poll_id = None
        try:
            event = self._download_events.get_nowait()
        except Empty:
            if self._download_cancel is not None:
                self._download_poll_id = self.after(50, self._poll_download)
            return
        kind, *data = event
        if kind == "progress":
            state, done, total = data
            if state == "Verifying":
                self.download_status.set("Verifying SHA-256 and package contents…")
            else:
                self.download_status.set(f"Downloading {done:,} of {total:,} bytes…")
                self.download_progress.configure(value=done, maximum=total)
            self._download_poll_id = self.after(50, self._poll_download)
            return
        self._download_cancel = None
        self.cancel_download.configure(state="disabled")
        self.retry.configure(state="normal")
        if kind == "verified":
            self._verified_path = Path(data[0])
            self.state_text.set("Verified Download")
            package = "Fallback" if self._current_result and self._current_result.asset_name and "-Fallback.zip" in self._current_result.asset_name else "Portable"
            instructions = manual_update_instructions(package)
            self.download_status.set(f"Verified {self._verified_path.name}\nSaved to {self._verified_path}\n\nManual Windows update:\n{instructions}")
            self.open_download_folder.configure(state="normal")
        elif kind == "canceled":
            self.state_text.set("Canceled")
            self.download_status.set("The download was canceled. No incomplete file was retained.")
            self.download.configure(state="normal" if self._current_result and self._current_result.state == "Update Available" else "disabled")
        else:
            self.state_text.set("Failed")
            self.download_status.set(f"The update could not be verified: {data[0]}")
            self.download.configure(state="normal" if self._current_result and self._current_result.state == "Update Available" else "disabled")

    def _cancel_download(self):
        if self._download_cancel is not None:
            self._download_cancel.set()
            self.cancel_download.configure(state="disabled")
            self.download_status.set("Canceling download…")

    def _open_download_folder(self):
        if self._verified_path is not None:
            try:
                import os
                os.startfile(self._verified_path.parent)
            except (AttributeError, OSError):
                self.download_status.set(f"Open this verified file in File Explorer: {self._verified_path}")

    def _open_release(self):
        if self._release_url:
            try:
                if not webbrowser.open(self._release_url):
                    self.message.set("Could not open a browser. Try again or visit the repository's Releases page.")
            except (OSError, webbrowser.Error):
                self.message.set("Could not open a browser. Visit the repository's Releases page.")

    def destroy(self):
        if self._download_cancel is not None:
            self._download_cancel.set()
        if self._download_poll_id is not None:
            try:
                self.after_cancel(self._download_poll_id)
            except tk.TclError:
                pass
            self._download_poll_id = None
        if self._poll_id is not None:
            try:
                self.after_cancel(self._poll_id)
            except tk.TclError:
                pass
            self._poll_id = None
        super().destroy()
