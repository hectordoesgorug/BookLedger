"""Dear PyGui Android companion setup and incoming-capture handling."""

from array import array
from queue import Empty
import shutil
import time

import dearpygui.dearpygui as dpg
import qrcode

from bookledger.services.mobile_connection import encode_pairing_qr
from bookledger.ui.windows_dialogs import choose_file


class DesktopMobile:
    def open_mobile_settings(self):
        self.show("Settings")
        self.settings_select(0)

    def mobile_settings(self):
        dpg.add_text("BookLedger Companion")
        dpg.add_text("", tag="mobile-status", wrap=850)
        with dpg.table(header_row=False, policy=dpg.mvTable_SizingStretchSame):
            dpg.add_table_column()
            dpg.add_table_column()
            with dpg.table_row():
                with self.panel(405) as panel:
                    self.heading("Available IPv4 addresses", panel)
                    dpg.add_text("", tag="mobile-addresses", wrap=430)
                    dpg.add_text("", tag="mobile-discovery", wrap=430)
                    dpg.add_button(
                        label="Refresh network addresses",
                        callback=self.refresh_mobile_network,
                    )
                    dpg.add_text("Mobile activity")
                    with dpg.child_window(
                        height=245, width=-1, tag="mobile-activity", border=False
                    ):
                        pass
                with self.panel(405) as panel:
                    self.heading("Pair Android companion", panel)
                    with dpg.child_window(width=-1, height=252, border=False):
                        dpg.add_image(self.blank, tag="mobile-qr", width=1, height=1)
                        dpg.add_text(
                            "Waiting for service.", tag="mobile-qr-placeholder"
                        )
                    dpg.add_text("", tag="mobile-credential", wrap=440)
                    with dpg.table(
                        header_row=False, policy=dpg.mvTable_SizingStretchSame
                    ):
                        dpg.add_table_column()
                        dpg.add_table_column()
                        with dpg.table_row():
                            dpg.add_button(
                                label="Export APK", width=-1, callback=self.export_apk
                            )
                            dpg.add_button(
                                label="Copy pairing code",
                                width=-1,
                                tag="mobile-copy",
                                callback=self.copy_pairing,
                            )
                        with dpg.table_row():
                            dpg.add_button(
                                label="New pairing code",
                                width=-1,
                                tag="mobile-new",
                                callback=self.new_pairing,
                            )
                            dpg.add_button(
                                label="Unpair device",
                                width=-1,
                                tag="mobile-unpair",
                                callback=self.unpair_device,
                            )
        dpg.add_spacer(height=8)
        with self.panel(208) as panel:
            self.heading("Connect your phone", panel)
            for index, step in enumerate(
                (
                    "1. Choose Export APK, transfer the APK to your Android phone and install BookLedger Companion.",
                    "2. Connect both devices to the same trusted local network or use this PC's hotspot.",
                    "3. Use the code above or choose New pairing code if it has expired.",
                    "4. On your phone, open Pair / Connect and choose Pair with desktop QR code. To pair manually, enter the desktop IPv4 address, port and temporary pairing code.",
                    "5. Confirm the connection before using Single Entry or Bulk Entry to capture and send books.",
                )
            ):
                with dpg.group(horizontal=True):
                    dpg.add_image(self.setup_icons[index], width=20, height=20)
                    dpg.add_text(step, wrap=900)
            dpg.add_text(
                "Local HTTP requests are authenticated but unencrypted. Use a trusted network.",
                wrap=900,
            )
        self._mobile_last_refresh = 0
        self._mobile_qr_payload = None
        self.refresh_mobile_view(force=True)

    def refresh_mobile_network(self):
        if not self.session.mobile_enabled:
            self.notice(
                "Mobile service",
                "Mobile networking is disabled in this isolated build.",
            )
            return
        self._work(
            self.session.mobile_connection_service.refresh_candidates,
            lambda value, error: self.refresh_mobile_view(force=True),
        )

    def refresh_mobile_view(self, force=False):
        if not dpg.does_item_exist("mobile-status"):
            return
        if (
            not force
            and time.monotonic() - getattr(self, "_mobile_last_refresh", 0) < 1
        ):
            return
        self._mobile_last_refresh = time.monotonic()
        service = self.session.mobile_connection_service
        status = service.status
        candidates = service.candidates
        credential = service.pairing_credential
        paired = service.paired
        invalid = service.needs_pairing_reset
        dpg.set_value(
            "mobile-status",
            f"Connection status: {status}"
            if self.session.mobile_enabled
            else "Connection status: disabled in isolated library",
        )
        dpg.set_value(
            "mobile-addresses",
            "\n".join(f"{x.address}:{service.active_port}" for x in candidates)
            or "No address available.",
        )
        dpg.set_value(
            "mobile-discovery", "DNS-SD discovery: " + service.discovery_status
        )
        payload = None
        if paired:
            message = f"This computer is paired with {service.paired_device_name}."
        elif invalid:
            message = "The saved token cannot be opened on this Windows account. Forget the saved pairing."
        elif credential and candidates and status == "ready":
            message = f"Manual pairing code (expires in {max(0, int(service.pairing_expires_at - time.monotonic()))} seconds):\n{credential}"
            payload = encode_pairing_qr(candidates, service.active_port, credential)
        elif status == "ready":
            message = "Pairing code expired. Generate a new code."
        else:
            message = "Waiting for service."
        dpg.set_value("mobile-credential", message)
        if dpg.does_item_exist("mobile-qr-placeholder"):
            dpg.configure_item("mobile-qr-placeholder", show=not bool(payload))
            dpg.set_value(
                "mobile-qr-placeholder",
                "Already paired"
                if paired
                else "Waiting for service"
                if not credential
                else "Pairing code",
            )
        dpg.configure_item("mobile-copy", enabled=bool(payload))
        dpg.configure_item(
            "mobile-new",
            enabled=self.session.mobile_enabled
            and status == "ready"
            and not paired
            and not invalid
            and not credential,
        )
        dpg.configure_item(
            "mobile-unpair",
            enabled=self.session.mobile_enabled and (paired or invalid),
            label="Forget saved pairing" if invalid else "Unpair device",
        )
        if payload != getattr(self, "_mobile_qr_payload", None):
            self.clear_mobile_texture()
            self._mobile_qr_payload = payload
            if payload:
                code = qrcode.QRCode(
                    error_correction=qrcode.constants.ERROR_CORRECT_M,
                    box_size=4,
                    border=4,
                )
                code.add_data(payload)
                code.make(fit=True)
                image = code.make_image(fill_color="black", back_color="white").convert(
                    "RGBA"
                )
                self._mobile_texture = dpg.add_static_texture(
                    image.width,
                    image.height,
                    array("f", (v / 255 for v in image.tobytes())),
                    parent="textures",
                )
                dpg.configure_item(
                    "mobile-qr",
                    texture_tag=self._mobile_texture,
                    width=image.width,
                    height=image.height,
                )
        if force:
            dpg.delete_item("mobile-activity", children_only=True)
            records = self.session.mobile_activity_store.latest()
            for row in records:
                dpg.add_text(
                    f"{row['created_at']}  {row['description']}",
                    parent="mobile-activity",
                    wrap=390,
                )
            if not records:
                dpg.add_text("No mobile activity yet.", parent="mobile-activity")

    def clear_mobile_texture(self):
        texture = getattr(self, "_mobile_texture", None)
        if dpg.does_item_exist("mobile-qr"):
            dpg.configure_item("mobile-qr", texture_tag=self.blank, width=1, height=1)
        if texture and dpg.does_item_exist(texture):
            dpg.delete_item(texture)
        self._mobile_texture = None
        self._mobile_qr_payload = None

    def copy_pairing(self):
        credential = self.session.mobile_connection_service.pairing_credential
        if credential:
            dpg.set_clipboard_text(credential)

    def new_pairing(self):
        self.session.mobile_connection_service.refresh_pairing_credential()
        self.refresh_mobile_view(force=True)

    def unpair_device(self):
        def unpair():
            self.session.mobile_connection_service.unpair()
            self.refresh_mobile_view(force=True)

        self.notice(
            "Unpair mobile device?",
            "This revokes the saved mobile token. The phone will need to pair again.",
            unpair,
        )

    def export_apk(self):
        source = self.session.paths.root / "mobile" / "BookLedger-Android.apk"
        if not source.is_file():
            self.notice(
                "APK unavailable",
                f"BookLedger-Android.apk was not found in {source.parent}.",
            )
            return
        destination = choose_file(
            self.hwnd,
            self.session.paths.root,
            "Export BookLedger Android APK",
            "Android package\0*.apk\0\0",
            source.name,
            True,
            "apk",
        )
        if destination:
            try:
                shutil.copy2(source, destination)
            except OSError as exc:
                self.notice("APK export failed", str(exc))
                return
            self.notice("APK export complete", str(destination))

    def poll_mobile(self):
        updated = False
        while True:
            try:
                event, value = self.session.mobile_events.get_nowait()
            except Empty:
                break
            updated = True
            if event == "reception":
                self.mobile_reception = bool(value)
                if dpg.does_item_exist("add"):
                    dpg.configure_item("add", enabled=not self.mobile_reception)
            elif event == "batch":
                self.mobile_batch_pending = True
        service = self.session.mobile_connection_service
        if dpg.does_item_exist("pairing-footer"):
            footer = (
                "Connected"
                if service.connected
                else "Paired"
                if service.paired
                else "Not Paired"
            )
            dpg.set_value("pairing-footer", footer)
        self.refresh_mobile_view(force=updated)
        if not self.session.mobile_enabled:
            return
        if (
            getattr(self, "mobile_batch_pending", True)
            and not dpg.does_item_exist("edit-form")
            and not dpg.does_item_exist("notice")
        ):
            self.mobile_batch_pending = False
            ready = self.session.mobile_incoming_store.ready_batches()
            if ready:
                self.resume_batch(ready[0])

    def resume_batch(self, batch_id):
        store = self.session.mobile_incoming_store
        pending = store.pending_captures(batch_id)
        if not pending:
            if store.has_unresolved_catalog_save(batch_id):
                self.notice(
                    "Incoming Photo Recovery Needed",
                    "Use Storage and Backup / Retry Recovery and restart BookLedger.",
                )
                return
            store.finish_batch_if_empty(batch_id)
            self.mobile_batch_pending = True
            self.notice(
                "Incoming Batch Complete",
                "All incoming books in this batch have been processed.",
            )
            return
        capture = pending[0]
        if not capture["photo_path"].is_file():
            self.notice(
                "Incoming Capture Needs Recovery",
                "The staged photograph is missing. The capture was retained.",
            )
            return
        self.form_open(capture=capture, batch=batch_id)

    def finish_incoming(self, batch, capture_id):
        if not self.session.mobile_incoming_store.finish_cataloged_capture(capture_id):
            self.notice(
                "Incoming Capture Needs Recovery",
                "The desktop copy is saved, but staged files need recovery.",
            )
            return
        self.resume_batch(batch)

    def discard_incoming(self, continue_batch=False):
        batch, capture_id = self.form_incoming

        def discard():
            if not self.session.mobile_incoming_store.discard_capture(capture_id):
                self.notice(
                    "Could Not Discard Capture", "The incoming capture was retained."
                )
                return
            self._close_form()
            if continue_batch:
                self.resume_batch(batch)

        self.notice(
            "Discard Incoming Capture",
            "Permanently discard this received book and its staged photograph? Other captures will be kept.",
            discard,
        )
