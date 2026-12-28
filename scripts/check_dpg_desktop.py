"""Interactive-Windows source smoke check for a disposable BookLedger library.

Run with an existing isolated fixture, never a personal library:
python scripts/check_dpg_desktop.py --library-root <fixture> --expected-copies 800
"""

from argparse import ArgumentParser
from pathlib import Path
import sys

from bookledger.paths import AppPaths
from bookledger.services.single_instance import LibraryInstanceLock
from bookledger.ui.desktop_session import DesktopSession


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--library-root", type=Path, required=True)
    parser.add_argument("--expected-copies", type=int, required=True)
    args = parser.parse_args()
    root = args.library_root.resolve()
    if not (root / "data" / "bookledger.sqlite3").is_file():
        parser.error("An existing disposable fixture is required")
    import dearpygui.dearpygui as dpg
    from bookledger.ui.desktop_dpg import DesktopApp, PAGES

    lock = LibraryInstanceLock(root)
    app = None
    session = None
    try:
        session = DesktopSession(AppPaths(root), isolated=True)
        app = DesktopApp(session)
        assert "tkinter" not in sys.modules
        assert "ttkbootstrap" not in sys.modules
        for page in PAGES:
            app.show(page)
            for _ in range(5):
                app.frame()
            if page in ("Dashboard", "Catalog"):
                app.wait_covers()
            print("Rendered", page)
        app.show("Catalog")
        app.wait_covers()
        expected = {row["copy_id"] for row in app.rows}
        assert len(expected) == args.expected_copies
        visited = set()
        from bookledger.ui import dpg_catalog as cr

        row_index = {row["copy_id"]: i for i, row in enumerate(app.rows)}
        # Visit enough scroll positions that each visible copy is sampled.
        steps = max(2, args.expected_copies // 4 + 1)
        for index in range(steps):
            dpg.set_y_scroll("grid", dpg.get_y_scroll_max("grid") * index / (steps - 1))
            app.pump()
            app.wait_layout()
            app.wait_covers()
            visited.update(app.visible)
            for cid in app.visible:
                row, col = divmod(row_index[cid], app.columns)
                assert app.cards[cid].position == (
                    col * (cr.CARD_WIDTH + cr.GAP) + cr.GAP // 2,
                    row * (cr.CARD_HEIGHT + cr.GAP) + cr.GAP // 2,
                ), cid
        assert visited == expected, (len(visited), len(expected))
        if expected:
            copy_id = app.rows[0]["copy_id"]
            app.details(copy_id)
            app.pump()
            app.details_close()
            app.form_open(copy_id)
            app.pump()
            app._close_form()
        assert session.verifier.verify().ok
        print(
            f"Verified all {len(visited)} Catalog identities, detail/edit windows and database integrity."
        )
    finally:
        try:
            if app:
                app.close()
            elif session:
                session.close()
        finally:
            lock.close()


if __name__ == "__main__":
    main()
