from __future__ import annotations

from datetime import datetime
import time
import tkinter as tk
from tkinter import messagebox, ttk

from PIL import Image, ImageTk
import qrcode

from bookledger.resources import render_svg_icon, resource_path
from bookledger.ui.status_colors import ERROR_COLOR, SUCCESS_COLOR, WARNING_COLOR, status_color_for_theme
from bookledger.services.mobile_connection import (
    MobileConnectionService,
    encode_pairing_qr,
)


class MobileAppSetupPanel(ttk.Frame):
    """Settings view for the local Android pairing service."""

    def __init__(self, parent, service: MobileConnectionService, activity_store, *, on_export_apk):
        super().__init__(parent, style="Workspace.TFrame")
        self.service = service
        self.activity_store = activity_store
        self._qr_image = None
        self._last_qr_payload = None
        self._refresh_after_id = None
        self.columnconfigure((0, 1), weight=1, uniform="mobile")
        self.rowconfigure(2, weight=1)

        ttk.Label(
            self,
            text="BookLedger Companion",
            style="SectionHeading.TLabel",
        ).grid(row=0, column=0, columnspan=2, sticky="w")
        self.status_var = tk.StringVar(value="Starting local service…")
        ttk.Label(self, textvariable=self.status_var, style="Shell.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(6, 12)
        )

        address_frame = ttk.LabelFrame(self, style="Settings.TLabelframe", text="Available IPv4 addresses", padding=10)
        address_frame.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        self.addresses_var = tk.StringVar(value="Searching network interfaces…")
        ttk.Label(
            address_frame, style="Intake.TLabel",
            textvariable=self.addresses_var,
            justify="left",
            wraplength=285,
        ).pack(anchor="nw")
        self.discovery_var = tk.StringVar(value="DNS-SD discovery: starting")
        ttk.Label(address_frame, style="Intake.TLabel", textvariable=self.discovery_var).pack(
            anchor="nw", pady=(8, 0)
        )
        ttk.Label(address_frame, text="Mobile activity", style="Card.TLabel").pack(anchor="w", pady=(14, 0))
        activity = ttk.Frame(address_frame, style="Card.TFrame")
        activity.pack(fill="both", expand=True, pady=(10, 0))
        self.activity_text = tk.Text(
            activity, width=1, highlightthickness=0, height=8, wrap="word", state="disabled",
            relief="flat", borderwidth=0, font=("Segoe UI", 9),
        )
        activity_scrollbar = ttk.Scrollbar(activity, orient="vertical", command=self.activity_text.yview)
        self.activity_text.configure(yscrollcommand=activity_scrollbar.set)
        self.activity_text.pack(side="left", fill="both", expand=True)
        activity_scrollbar.pack(side="right", fill="y")
        self.bind("<<ThemeChanged>>", self._style_activity, add="+")
        self._style_activity()

        pairing_frame = ttk.LabelFrame(self, style="Settings.TLabelframe", text="Pair Android companion", padding=10)
        pairing_frame.grid(row=2, column=1, sticky="nsew", padx=(8, 0))
        self.qr_label = ttk.Label(pairing_frame, style="Intake.TLabel", text="Waiting for service…", anchor="center")
        pairing_frame.columnconfigure(0, weight=1)
        pairing_frame.rowconfigure(0, weight=1, minsize=250)
        self.qr_label.grid(row=0, column=0, sticky="nsew")
        self.credential_var = tk.StringVar()
        self.credential_label = ttk.Label(
            pairing_frame, style="Intake.TLabel",
            textvariable=self.credential_var,
            font=("Consolas", 9),
            wraplength=285, anchor="center",
            justify="center",
        )
        self.credential_label.grid(row=1, column=0, sticky="ew", pady=(8, 4))
        line_height = self.credential_label.winfo_reqheight()

        def fit_credential(event):
            self.credential_label.configure(wraplength=max(260, event.width - 32))
            lines = 4 if event.width < 380 else 2
            pairing_frame.rowconfigure(1, minsize=line_height * lines + 12)

        pairing_frame.bind("<Configure>", fit_credential)

        actions = ttk.Frame(pairing_frame, style="Card.TFrame")
        actions.grid(row=2, column=0, sticky="ew")
        actions.columnconfigure((0, 1), weight=1, uniform="pairing")
        self.export_button = ttk.Button(actions, text="Export APK", command=on_export_apk)
        self.copy_button = ttk.Button(actions, text="Copy pairing code", command=self._copy_credential)
        self.refresh_button = ttk.Button(actions, text="New pairing code", command=self._refresh_credential)
        self.unpair_button = ttk.Button(actions, text="Unpair device", command=self._unpair)
        for i, button in enumerate((self.export_button, self.copy_button, self.refresh_button, self.unpair_button)):
            button.configure(style="Compact.Filter.Library.TButton")
            button.grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3)

        guide = ttk.Frame(self, style="LibraryPanel.TFrame", padding=(14, 10))
        guide.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Label(guide, text="Connect your phone", style="DashboardHeading.TLabel").pack(anchor="w")
        instructions = (
            "Choose Export APK, transfer the APK to your Android phone and install BookLedger Companion.",
            "Connect both devices to the same trusted local network or use this PC’s hotspot.",
            "Use the code above or choose New pairing code if it has expired.",
            "On your phone, open Pair / Connect and choose Pair with desktop QR code. To pair manually, "
            "enter the desktop IPv4 address, port and temporary pairing code, then tap Pair manually.",
            "Confirm the connection before using Single Entry or Bulk Entry to capture and send books.",
        )
        steps = ttk.Frame(guide, style="Card.TFrame")
        steps.pack(fill="x", pady=(3, 0))
        steps.columnconfigure(1, weight=1)
        self._step_icons = []
        size = round(self.winfo_fpixels("1i") * 20 / 96)
        for row, (name, instruction) in enumerate(zip(("phone", "wifi", "qr", "link", "check"), instructions, strict=True)):
            icon = ttk.Label(steps, style="Card.TLabel")
            icon.grid(row=row, column=0, sticky="n", padx=(0, 8), pady=2)
            raster = render_svg_icon(resource_path("assets", f"setup-{name}.svg"),
                                     frame_size=size, content_size=size - 2)
            if raster is not None:
                self._step_icons.append((icon, raster.getchannel("A")))
            line = ttk.Label(steps, style="Detail.TLabel", text=f"{row + 1}.  {instruction}", wraplength=600)
            line.grid(row=row, column=1, sticky="nw", pady=3)
        self._style_steps()
        steps.bind("<<ThemeChanged>>", self._style_steps)
        lines = []
        ttk.Separator(guide).pack(fill="x", pady=6)
        for message in (
            "If Windows Firewall asks, allow BookLedger on Private networks. BookLedger does not change firewall rules.",
            "Local HTTP requests are authenticated but unencrypted. A network observer could read credentials. "
            "Use a trusted network.",
        ):
            line = ttk.Label(guide, style="Detail.TLabel", text=message, wraplength=630)
            line.pack(anchor="w", pady=1)
            lines.append(line)

        def fit_instructions(event):
            for line in steps.grid_slaves(column=1):
                line.configure(wraplength=max(260, event.width - size - 44))
            for line in lines:
                line.configure(wraplength=max(300, event.width - 36))

        guide.bind("<Configure>", fit_instructions)

        self.service.start()
        self.refresh_activity()
        self._refresh_after_id = self.after(250, self._refresh_view)

    def _style_steps(self, _event=None):
        color = ttk.Style(self).lookup("Metric.TLabel", "foreground") or "#00736f"
        for label, mask in self._step_icons:
            glyph = Image.new("RGBA", mask.size, color)
            glyph.putalpha(mask)
            label.image = ImageTk.PhotoImage(glyph, master=self)
            label.configure(image=label.image)

    def _style_activity(self, _event=None):
        style = ttk.Style(self)
        self.activity_text.configure(background=style.lookup("Card.TFrame", "background"),
                                     foreground=style.lookup("Intake.TLabel", "foreground"))
        for tag, color in (("success", SUCCESS_COLOR), ("warning", WARNING_COLOR), ("error", ERROR_COLOR)):
            self.activity_text.tag_configure(tag, foreground=status_color_for_theme(color, style.theme_use()))

    def refresh_activity(self):
        entries = self.activity_store.latest()
        self.activity_text.configure(state="normal")
        self.activity_text.delete("1.0", "end")
        if not entries:
            self.activity_text.insert("end", "No mobile activity yet.")
        for entry in entries:
            try:
                timestamp = datetime.fromisoformat(entry["created_at"].replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
            except (ValueError, AttributeError):
                timestamp = ""
            start = self.activity_text.index("end-1c")
            self.activity_text.insert("end", f"{timestamp}  {entry['description']}\n", entry["level"])
            if entry["level"] == "neutral":
                self.activity_text.tag_add("neutral", start, "end-1c")
        self.activity_text.configure(state="disabled")

    def _refresh_view(self):
        self._refresh_after_id = None
        if not self.winfo_exists():
            return

        status = self.service.status
        discovery_status = self.service.discovery_status
        self.discovery_var.set(f"DNS-SD discovery: {discovery_status}")
        if status == "starting":
            self.status_var.set("Starting local service…")
        elif status == "ready":
            self.status_var.set("Ready for pairing")
        elif status == "paired":
            self.status_var.set(f"Paired with {self.service.paired_device_name}")
        elif status == "error":
            self.status_var.set(f"Service error: {self.service.error}")
        elif status == "stopping":
            self.status_var.set("Stopping local service…")
        else:
            self.status_var.set("Service inactive")

        candidates = self.service.candidates
        if candidates:
            self.addresses_var.set(
                "\n".join(
                    f"{item.interface}: {item.address}:{self.service.active_port}"
                    for item in candidates
                )
            )
        elif status in ("ready", "paired", "error"):
            self.addresses_var.set(
                "No usable private IPv4 address was found. Check that Wi-Fi or the "
                "Windows hotspot is connected."
            )
        else:
            self.addresses_var.set("Searching network interfaces…")

        credential = self.service.pairing_credential
        if self.service.paired:
            self.credential_var.set(
                f"This computer is paired with {self.service.paired_device_name}."
            )
            self.qr_label.configure(image="", text="Already paired")
            self._qr_image = None
            self.copy_button.configure(state="disabled")
            self.refresh_button.configure(state="disabled")
            self.unpair_button.configure(state="normal")
        elif credential and candidates and status == "ready":
            self.credential_var.set(
                f"Manual pairing code (expires in {self._remaining_seconds()} seconds):\n{credential}"
            )
            payload = encode_pairing_qr(
                candidates,
                self.service.active_port,
                credential,
            )
            self._show_qr(payload)
            self.copy_button.configure(state="normal")
            self.refresh_button.configure(state="disabled")
            self.unpair_button.configure(state="disabled")
        elif self.service.needs_pairing_reset:
            self.credential_var.set(
                "The saved token cannot be opened on this Windows account. "
                "Forget the saved pairing to pair again."
            )
            self.qr_label.configure(image="", text="Saved pairing needs attention")
            self._qr_image = None
            self.copy_button.configure(state="disabled")
            self.refresh_button.configure(state="disabled")
            self.unpair_button.configure(
                text="Forget saved pairing",
                state="normal",
            )
        elif status == "ready":
            self.credential_var.set(
                "Pairing code expired. Generate a new code."
                if candidates
                else ""
            )
            self.qr_label.configure(
                image="",
                text=(
                    "Create a new pairing code"
                    if candidates
                    else "No network address available"
                ),
            )
            self._qr_image = None
            self._last_qr_payload = None
            self.copy_button.configure(state="disabled")
            self.refresh_button.configure(
                state="normal" if candidates and not credential else "disabled"
            )
            self.unpair_button.configure(text="Unpair device", state="disabled")
        else:
            self.credential_var.set("")
            self.qr_label.configure(image="", text="Waiting for service…")
            self._qr_image = None
            self.copy_button.configure(state="disabled")
            self.refresh_button.configure(state="disabled")
            self.unpair_button.configure(text="Unpair device", state="disabled")

        if (
            not credential
            and not self.service.paired
            and status == "ready"
        ):
            self.refresh_button.configure(state="normal")
        self._refresh_after_id = self.after(1000, self._refresh_view)

    def _remaining_seconds(self) -> int:
        return max(0, int(self.service.pairing_expires_at - time.monotonic()))

    def _show_qr(self, payload: str):
        if payload == self._last_qr_payload:
            return
        code = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=4,
            border=4,
        )
        code.add_data(payload)
        code.make(fit=True)
        image = code.make_image(fill_color="black", back_color="white").convert("RGB")
        # Larger address lists can produce a larger QR. Keep that space on expiry.
        frame = self.qr_label.master
        frame.rowconfigure(0, minsize=max(image.height + 6, frame.rowconfigure(0, "minsize")))
        self._qr_image = ImageTk.PhotoImage(image, master=self)
        self.qr_label.configure(image=self._qr_image, text="")
        self._last_qr_payload = payload

    def _copy_credential(self):
        credential = self.service.pairing_credential
        if not credential:
            return
        self.clipboard_clear()
        self.clipboard_append(credential)
        self.status_var.set("Pairing code copied. It expires shortly.")

    def _refresh_credential(self):
        if not self.service.refresh_pairing_credential():
            self.status_var.set("Could not create a new pairing code.")
        self._last_qr_payload = None

    def _unpair(self):
        if not self.service.paired and not self.service.needs_pairing_reset:
            return
        title = (
            "Forget saved pairing?"
            if self.service.needs_pairing_reset
            else "Unpair mobile device?"
        )
        detail = (
            "The saved token cannot be used. Remove it before pairing this computer again."
            if self.service.needs_pairing_reset
            else "This revokes the saved mobile token. The phone will need to pair again."
        )
        if not messagebox.askyesno(title, detail, parent=self):
            return
        try:
            self.service.unpair()
        except Exception as exc:
            self.status_var.set(
                f"Could not unpair the mobile device ({type(exc).__name__})."
            )
            return
        self._last_qr_payload = None
        self.status_var.set("Mobile device unpaired. Ready for a new pairing.")

    def destroy(self):
        if self._refresh_after_id is not None:
            try:
                self.after_cancel(self._refresh_after_id)
            except tk.TclError:
                pass
            self._refresh_after_id = None
        super().destroy()
