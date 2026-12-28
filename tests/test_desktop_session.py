from bookledger.paths import AppPaths
from bookledger.ui.desktop_session import DesktopSession
from bookledger.ui.desktop_presentation import _catalog_sort_rows, _sold_last_sort


def test_isolated_desktop_session_uses_portable_services(tmp_path, monkeypatch):
    profile = tmp_path / "profile"
    profile.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(profile))
    root = tmp_path / "library"
    root.mkdir()
    session = DesktopSession(AppPaths(root), isolated=True)
    try:
        assert session.paths.database.is_file()
        assert session.paths.provider_config.is_file()
        assert session.catalog.list_copies() == []
        assert session.verifier.verify().ok
        assert session.config_store.fallback_path is None
        assert session.currency == "PHP"
        assert not session.mobile_connection_service.connected
        archive = session.backups.create_backup()
        assert archive.is_relative_to(session.paths.backups)
        assert session.backups.verify_archive(archive)[0]
        assert not list(profile.iterdir())
    finally:
        session.close()


def test_desktop_sort_order_keeps_copy_identity_and_sold_last():
    rows = [
        {"copy_id": 3, "title": "A", "display_price_minor": 100, "status": "Sold"},
        {"copy_id": 1, "title": "a", "display_price_minor": 100, "status": "Available"},
        {"copy_id": 2, "title": "B", "display_price_minor": 50, "status": "Listed"},
    ]
    assert [r["copy_id"] for r in _catalog_sort_rows(rows)] == [1, 3, 2]
    assert [r["copy_id"] for r in _catalog_sort_rows(rows, "Price")] == [2, 1, 3]
    assert [
        r["copy_id"] for r in _sold_last_sort(rows, lambda row: row["copy_id"], True)
    ] == [2, 1, 3]


def test_photo_cache_rejects_non_library_paths(tmp_path):
    from bookledger.ui.dpg_catalog import photo_key

    outside = tmp_path.parent / "unmanaged.jpg"
    row = {"photo_path": str(outside), "status": "Available"}
    path, revision, sold = photo_key(row, tmp_path)
    assert path == tmp_path.resolve()
    assert revision is None
    assert not sold


def test_new_desktop_import_does_not_load_tkinter():
    import subprocess
    import sys

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import bookledger.ui.desktop_dpg,sys; assert 'tkinter' not in sys.modules; assert 'ttkbootstrap' not in sys.modules",
        ],
        check=True,
        timeout=30,
    )


def test_catalog_sort_by_copy_categories_is_case_insensitive_and_stable():
    rows = [
        dict(
            copy_id=3,
            genre="Fiction",
            condition="Good",
            location="Shelf A",
            status="Sold",
        ),
        dict(
            copy_id=2,
            genre="fiction",
            condition="good",
            location="shelf a",
            status="Sold",
        ),
        dict(
            copy_id=1,
            genre="Biography",
            condition="Fair",
            location="Box B",
            status="Available",
        ),
    ]
    for field in ("Genre", "Condition", "Location", "Status"):
        assert [row["copy_id"] for row in _catalog_sort_rows(rows, field)] == [1, 2, 3]
        assert [row["copy_id"] for row in _catalog_sort_rows(rows, field, True)] == [
            3,
            2,
            1,
        ]
