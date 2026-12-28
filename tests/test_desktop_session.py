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
