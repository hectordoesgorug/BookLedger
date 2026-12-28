"""Windows entry point for the Dear PyGui desktop migration."""

from __future__ import annotations

import argparse
from pathlib import Path

from bookledger.paths import AppPaths
from bookledger.services.single_instance import LibraryInstanceLock
from bookledger.ui.desktop_session import DesktopSession


def main(argv=None):
    parser = argparse.ArgumentParser(description="BookLedger Dear PyGui desktop")
    parser.add_argument(
        "--library-root",
        type=Path,
        required=True,
        help="Explicit isolated test library; production startup is not migrated yet",
    )
    args = parser.parse_args(argv)
    if not (args.library_root / "data" / "bookledger.sqlite3").is_file():
        parser.error("Select an existing isolated BookLedger test library")
    paths = AppPaths(args.library_root)
    lock = LibraryInstanceLock(paths.root)
    try:
        from bookledger.ui.desktop_dpg import DesktopApp
        import dearpygui.dearpygui as dpg

        session = DesktopSession(paths, isolated=True)
        app = DesktopApp(session)
        try:
            while dpg.is_dearpygui_running():
                app.frame()
        finally:
            app.close()
    finally:
        lock.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
