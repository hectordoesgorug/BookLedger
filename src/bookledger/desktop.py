"""BookLedger Windows desktop entry point."""

from __future__ import annotations

import argparse
import ctypes
from pathlib import Path
import sys

from bookledger.config import APP_NAME
from bookledger.paths import AppPaths
from bookledger.services.single_instance import (
    LibraryAlreadyRunning,
    LibraryInstanceLock,
    LibraryLockError,
)
from bookledger.ui.desktop_session import DesktopSession


def startup_message(message, warning=False):
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.MessageBoxW(
                None, message, APP_NAME, (0x30 if warning else 0x10) | 0x10000
            )
            return
        except (AttributeError, OSError):
            pass
    print(f"{APP_NAME}: {message}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description="BookLedger Dear PyGui desktop")
    parser.add_argument(
        "--library-root",
        type=Path,
        help="Use an explicit isolated library instead of the portable application root",
    )
    parser.add_argument(
        "--enable-mobile-test",
        action="store_true",
        help="Enable trusted local-network pairing for an explicitly isolated test library",
    )
    args = parser.parse_args(argv)
    if args.enable_mobile_test and args.library_root is None:
        parser.error("--enable-mobile-test requires --library-root")
    if (
        args.library_root
        and not (args.library_root / "data" / "bookledger.sqlite3").is_file()
    ):
        parser.error("Select an existing isolated BookLedger test library")
    paths = AppPaths(args.library_root)
    try:
        lock = LibraryInstanceLock(paths.root)
    except LibraryAlreadyRunning:
        startup_message(
            "BookLedger is already open for this library. Close the other window first.",
            warning=True,
        )
        return 0
    except LibraryLockError as exc:
        startup_message(
            f"BookLedger could not verify exclusive library access.\n\n{exc}"
        )
        return 1
    session = None
    app = None
    try:
        from bookledger.ui.desktop_dpg import DesktopApp
        import dearpygui.dearpygui as dpg

        session = DesktopSession(paths, isolated=args.library_root is not None)
        if args.enable_mobile_test:
            session.mobile_enabled = True
        app = DesktopApp(session)
        if session.mobile_enabled:
            session.mobile_connection_service.start()
        while dpg.is_dearpygui_running():
            app.frame()
        return 0
    finally:
        try:
            if app:
                app.close()
            elif session:
                session.close()
        finally:
            lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
