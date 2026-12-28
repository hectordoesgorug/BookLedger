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
    parser.add_argument("--dialogs-only", action="store_true")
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
        # Primary-window promotion must not remove the shell's scroll lock.
        shell_flags = dpg.get_item_configuration("main")
        assert shell_flags["no_scrollbar"] and shell_flags["no_scroll_with_mouse"]
        assert shell_flags["no_move"]
        assert "tkinter" not in sys.modules
        assert "ttkbootstrap" not in sys.modules
        app.show("Inventory")
        app.pump()
        assert len(app.rows) == args.expected_copies
        if app.rows:
            # Details is read-only and dismisses only on a backdrop click.
            app.details(app.rows[0]["copy_id"])
            app.pump()
            assert dpg.get_item_state("details-dialog")["visible"]
            x, y = dpg.get_item_pos("details-dialog")
            pointer = dpg.get_mouse_pos
            try:
                dpg.get_mouse_pos = lambda **kwargs: (x + 20, y + 20)
                app.context_outside()
                assert dpg.does_item_exist("details-dialog")
                dpg.get_mouse_pos = lambda **kwargs: (1, 1)
                app.context_outside()
                assert not dpg.does_item_exist("details-dialog")
                assert app.page == "Inventory"
            finally:
                dpg.get_mouse_pos = pointer
            app.pump()
            app.form_open(app.rows[0]["copy_id"])
            app.pump()
            left_fields = (
                "title",
                "subtitle",
                "author",
                "isbn",
                "genre",
                "publisher",
                "publication_year",
                "book_details",
                "format",
                "condition",
            )
            right_fields = ("edition", "page_count", "srp", "location", "price")
            for fields in (left_fields, right_fields):
                starts = [dpg.get_item_rect_min("form-" + key)[0] for key in fields]
                assert max(starts) - min(starts) <= 2, (fields, starts)

            def assert_field_spacing():
                right_edges = []
                for left, right in (
                    ("genre", "edition"),
                    ("publisher", "page_count"),
                    ("publication_year", "srp"),
                    ("format", "location"),
                    ("condition", "price"),
                ):
                    left_x = dpg.get_item_rect_min("form-" + left)[0]
                    left_width = dpg.get_item_rect_size("form-" + left)[0]
                    right_label_x = dpg.get_item_rect_min("form-label-" + right)[0]
                    assert 14 <= right_label_x - left_x - left_width <= 18
                    right_edges.append(
                        dpg.get_item_rect_min("form-" + right)[0]
                        + dpg.get_item_rect_size("form-" + right)[0]
                    )
                title_end = (
                    dpg.get_item_rect_min("form-title")[0]
                    + dpg.get_item_rect_size("form-title")[0]
                )
                assert all(abs(edge - title_end) <= 2 for edge in right_edges)
                for field in ("location", "price"):
                    assert (
                        dpg.get_item_rect_min("form-choose-photo")[0]
                        == dpg.get_item_rect_min("form-" + field)[0]
                    )
                    assert (
                        dpg.get_item_rect_size("form-choose-photo")[0]
                        == dpg.get_item_rect_size("form-" + field)[0]
                    )

            assert_field_spacing()
            assert all(
                dpg.does_item_exist(tag)
                for tag in ("form-save", "form-refresh", "form-clear", "form-cancel")
            )
            # Programmatic displacement and resizing must preserve centered modal controls.
            from bookledger.ui.dpg_window import client_size, client_resize

            def assert_form_visible():
                for _ in range(10):
                    app.frame()
                    x, y = dpg.get_item_pos("edit-form")
                    width, height = dpg.get_item_rect_size("edit-form")
                    viewport_width, viewport_height = client_size(app.hwnd)
                    if (
                        width > 0
                        and height > 0
                        and 0 <= x <= viewport_width - width
                        and 0 <= y <= viewport_height - height
                        and abs(2 * x + width - viewport_width) <= 2
                        and abs(2 * y + height - viewport_height) <= 2
                    ):
                        config = dpg.get_item_configuration("edit-form")
                        assert (
                            config["no_move"]
                            and config["no_resize"]
                            and config["no_collapse"]
                        )
                        return
                raise AssertionError(
                    (x, y, width, height, viewport_width, viewport_height)
                )

            for pos in ((-5000, 20), (5000, 20), (20, -5000), (20, 5000)):
                dpg.set_item_pos("edit-form", pos)
                assert_form_visible()
            original_size = client_size(app.hwnd)
            original_form_size = dpg.get_item_rect_size("edit-form")
            try:
                client_resize(app.hwnd, 1000, 650)
                app.pump()
                assert_form_visible()
            finally:
                client_resize(app.hwnd, *original_size)
            app.pump()
            assert_form_visible()
            assert dpg.get_item_rect_size("edit-form") == original_form_size
            app._close_form()
            app.pump()
            app.form_open()
            app.pump()
            assert_field_spacing()
            dpg.set_value("form-title", "Unsaved synthetic title")
            dpg.set_item_pos("edit-form", (-5000, -5000))
            assert_form_visible()
            assert dpg.get_value("form-title") == "Unsaved synthetic title"
            # Cancel and confirm must work while a dirty Add form is open.
            app.form_close()
            for _ in range(6):
                app.frame()
            assert dpg.get_item_state("notice")["visible"]
            dpg.get_item_callback("notice-cancel")()
            app.pump()
            assert dpg.get_item_state("edit-form")["visible"]
            assert dpg.get_value("form-title") == "Unsaved synthetic title"
            app.form_close()
            app.pump()
            assert dpg.get_item_state("notice")["visible"]
            app.escape()
            app.pump()
            assert dpg.get_item_state("edit-form")["visible"]
            assert dpg.get_value("form-title") == "Unsaved synthetic title"
            app.form_close()
            app.pump()
            assert dpg.get_item_state("notice")["visible"]
            dpg.get_item_callback("notice-confirm")()
            app.pump()
            assert not dpg.does_item_exist("edit-form")
            assert not dpg.does_item_exist("notice")
            app.form_open()
            app.pump()
            app.form_close()
            app.pump()
            assert not dpg.does_item_exist("edit-form")
            assert not dpg.does_item_exist("notice")
            print(
                "Verified fixed centered Add/Edit dialogs, resize restoration, discard confirmation, and unsaved input preservation."
            )
        if args.dialogs_only:
            assert session.verifier.verify().ok
            # Verify the actual Win32 close message is safe while a modal exists.
            from ctypes import wintypes as W
            from bookledger.ui.dpg_window import USER

            app.form_open()
            app.pump()
            dpg.set_value("form-title", "Unsaved synthetic shutdown")
            app.form_close()
            app.pump()
            assert dpg.get_item_state("notice")["visible"]
            USER.PostMessageW.argtypes = (W.HWND, W.UINT, W.WPARAM, W.LPARAM)
            assert USER.PostMessageW(app.hwnd, 0x0010, 0, 0)
            for _ in range(20):
                if not dpg.is_dearpygui_running():
                    break
                app.frame()
            assert not dpg.is_dearpygui_running()
            print("Verified native window close with an open confirmation.")
            return
        for page in PAGES:
            app.show(page)
            for _ in range(5):
                app.frame()
            if page in ("Dashboard", "Catalog"):
                app.wait_covers()
            print("Rendered", page)
        app.show("Sale History")
        for _ in range(5):
            app.frame()
        sales_rows = dpg.get_item_children("sales-table", 1)

        def sales_width():
            return sum(
                dpg.get_item_rect_size(cell)[0]
                for cell in dpg.get_item_children(sales_rows[0], 1)
            )

        previous_width = sales_width() if sales_rows else 0
        app.collapse()
        for _ in range(20):
            app.frame()
            if not sales_rows or sales_width() > previous_width:
                break
        assert dpg.get_item_configuration("brand")["texture_tag"] == app.brand_icon
        if sales_rows:
            assert sales_width() > previous_width, (previous_width, sales_width())
        app.collapse()
        for _ in range(5):
            app.frame()
        assert dpg.get_item_configuration("brand")["texture_tag"] == app.banner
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
            app.copy_context(copy_id)
            for _ in range(5):
                app.frame()
            menu_width, menu_height = dpg.get_item_rect_size("copy-context")
            assert menu_width <= 200 and menu_height <= 180
            actions = dpg.get_item_children("copy-context", 1)
            assert len(actions) == 8
            _, last_y = dpg.get_item_rect_min(actions[-1])
            _, last_height = dpg.get_item_rect_size(actions[-1])
            assert (
                last_y + last_height
                <= dpg.get_item_pos("copy-context")[1] + menu_height
            )
            app.close_context()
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
