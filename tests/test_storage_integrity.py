"""Regression coverage for startup photo identity and archive integrity."""
import hashlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from bookledger.db.database import Database
from bookledger.paths import AppPaths
from bookledger.services.backups import BackupService
from bookledger.services.catalog import CatalogService
from bookledger.services.lifecycle import CopyLifecycleService
from bookledger.services.verification import VerificationService


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _library(tmp_path):
    paths = AppPaths(tmp_path / "library")
    paths.prepare()
    db = Database(paths.database)
    catalog = CatalogService(db, paths.data)
    source = tmp_path / "cover.png"
    Image.new("RGB", (120, 180), "blue").save(source)
    staged = catalog.photos.import_and_compress(source)
    copy_id = catalog.create_copy({
        "title": "Storage audit book", "author": "Test Author", "isbn": "",
        "genre": "Science", "format": "Paperback", "condition": "Good",
        "location": "Not Specified", "price": "250", "photo_path": str(staged),
    })
    catalog.change_status(copy_id, "Sold")
    catalog.change_status(copy_id, "Available", void_reason="Returned Order")
    return paths, db, catalog, copy_id


def _path(db, copy_id):
    with db.connect() as conn:
        return conn.execute("SELECT photo_path FROM copies WHERE id=?", (copy_id,)).fetchone()[0]


def _assert_trash(paths, db, copy_id, original_hash):
    assert _path(db, copy_id) == f"trash/{copy_id}.jpg"
    assert _hash(paths.trash / f"{copy_id}.jpg") == original_hash
    assert not (paths.photos / f"{copy_id}.jpg").exists()
    assert VerificationService(db, paths.data).verify().ok


def test_startup_migration_keeps_canonical_active_and_trash_bytes(tmp_path):
    paths, db, catalog, copy_id = _library(tmp_path)
    source = tmp_path / "second.png"
    Image.new("RGB", (120, 180), "green").save(source)
    staged = catalog.photos.import_and_compress(source)
    sibling = catalog.create_copy({
        "title": "Storage audit book", "author": "Test Author", "genre": "Science",
        "format": "Paperback", "condition": "Good", "location": "Not Specified",
        "price": "250", "photo_path": str(staged),
    }, existing_book_id=catalog.get_copy(copy_id)["book_id"])
    photo_hash = _hash(paths.photos / f"{copy_id}.jpg")
    active_hash = _hash(paths.photos / f"{sibling}.jpg")
    lifecycle = CopyLifecycleService(db, paths.data)
    lifecycle.trash_copy(copy_id)
    for _ in range(2):
        paths.migrate_legacy_photos(Database(paths.database))
        _assert_trash(paths, db, copy_id, photo_hash)
        assert _hash(paths.photos / f"{sibling}.jpg") == active_hash
    assert lifecycle.restore_latest() == copy_id
    paths.migrate_legacy_photos(Database(paths.database))
    assert _hash(paths.photos / f"{copy_id}.jpg") == photo_hash
    assert VerificationService(db, paths.data).verify().ok
    assert catalog.get_copy_details(copy_id)["sale_history"][0]["void_reason"] == "Returned Order"


def test_actual_application_restart_preserves_trash_and_undo_delete(tmp_path):
    paths, db, catalog, copy_id = _library(tmp_path)
    code = catalog.get_copy(copy_id)["copy_code"]
    expected = catalog.get_copy_details(copy_id)
    original_hash = _hash(paths.photos / f"{copy_id}.jpg")
    # A fresh interpreter for each startup preserves the real ttkbootstrap
    # startup lifecycle without reusing its process-wide Style singleton.
    child = """
import hashlib, sys, os
from pathlib import Path
from unittest.mock import Mock
from bookledger import app as desktop
from bookledger.paths import AppPaths
from bookledger.services.verification import VerificationService
root, mode, copy_id, code, original_hash = sys.argv[1:]
copy_id = int(copy_id)
os.environ["LOCALAPPDATA"] = os.environ["APPDATA"] = str(Path(root) / "profile")
desktop.MobileConnectionService = lambda *_a, **_k: Mock(
    paired=False, connected=False, status="ready", candidates=[],
    discovery_status="inactive", pairing_credential=None, needs_pairing_reset=False)
app = desktop.BookLedgerApp(AppPaths(Path(root)))
try:
    app.update()
    if mode == "trash":
        app.lifecycle.trash_copy(copy_id)
    if mode in ("trash", "undo"):
        assert app.lifecycle.trash_count() == 1
        assert (app.paths.trash / f"{copy_id}.jpg").is_file()
        assert not (app.paths.photos / f"{copy_id}.jpg").exists()
        assert hashlib.sha256((app.paths.trash / f"{copy_id}.jpg").read_bytes()).hexdigest() == original_hash
        assert VerificationService(app.db, app.paths.data).verify().ok
        if mode == "undo":
            assert app.lifecycle.restore_latest() == copy_id
    if mode in ("undo", "restart"):
        assert app.catalog.get_copy(copy_id)["copy_code"] == code
        assert app.lifecycle.trash_count() == 0
        assert hashlib.sha256((app.paths.photos / f"{copy_id}.jpg").read_bytes()).hexdigest() == original_hash
        assert VerificationService(app.db, app.paths.data).verify().ok
finally:
    app._close_application()
"""
    for mode in ("trash", "undo", "restart"):
        subprocess.run([sys.executable, "-c", child, str(paths.root), mode, str(copy_id), code, original_hash],
                       check=True, timeout=45)
    after = catalog.get_copy_details(copy_id)
    for field in ("copy_id", "copy_uuid", "copy_code", "book_id", "title", "status", "sale_history"):
        assert after[field] == expected[field]


@pytest.mark.parametrize("operation", ["trash", "restore"])
def test_startup_defers_interrupted_move_before_checking_missing_source(tmp_path, operation):
    paths, db, catalog, copy_id = _library(tmp_path)
    lifecycle = CopyLifecycleService(db, paths.data)
    active, trashed = paths.photos / f"{copy_id}.jpg", paths.trash / f"{copy_id}.jpg"
    original_hash = _hash(active)
    if operation == "restore":
        lifecycle.trash_copy(copy_id)
    source, target = (active, trashed) if operation == "trash" else (trashed, active)
    with db.connect() as conn:
        conn.execute("INSERT INTO storage_operations(operation,copy_id,source_path,target_path) VALUES(?,?,?,?)",
                     (operation, copy_id, source.relative_to(paths.data).as_posix(), target.relative_to(paths.data).as_posix()))
    source.rename(target)  # Crash after file move, before DB commit.
    paths.migrate_legacy_photos(Database(paths.database))
    assert not source.exists()
    assert _hash(target) == original_hash
    assert lifecycle.retry_pending_operations() == ()
    assert VerificationService(db, paths.data).verify().ok
    assert _path(db, copy_id) == target.relative_to(paths.data).as_posix()


def _affected(paths, db, copy_id):
    CopyLifecycleService(db, paths.data).trash_copy(copy_id)
    trash = paths.trash / f"{copy_id}.jpg"
    active = paths.photos / f"{copy_id}.jpg"
    # Reproduce a recompressed/mismatched active copy, keeping both files.
    with Image.open(trash) as im:
        im.save(active, "JPEG", quality=35)
    assert _hash(active) != _hash(trash)
    with db.connect() as conn:
        conn.execute("UPDATE copies SET photo_path=? WHERE id=?", (f"photos/{copy_id}.jpg", copy_id))
    return active, trash


def test_affected_trash_requires_explicit_recovery_and_preserves_both_images(tmp_path):
    paths, db, _, copy_id = _library(tmp_path)
    active, trash = _affected(paths, db, copy_id)
    hashes = (_hash(active), _hash(trash))
    with pytest.raises(RuntimeError, match="Trash|trash"):
        paths.migrate_legacy_photos(db)
    assert (_hash(active), _hash(trash)) == hashes
    assert _path(db, copy_id) == f"photos/{copy_id}.jpg"
    assert CopyLifecycleService(db, paths.data).trash_count() == 1


def test_missing_canonical_photo_is_not_silently_skipped(tmp_path):
    paths, db, _, copy_id = _library(tmp_path)
    photo = paths.photos / f"{copy_id}.jpg"
    photo.rename(tmp_path / "preserved.jpg")
    with pytest.raises(RuntimeError, match="missing"):
        paths.migrate_legacy_photos(db)
    assert not photo.exists()
    assert (tmp_path / "preserved.jpg").is_file()


def test_legacy_photo_in_trash_is_migrated_to_trash_and_source_retained(tmp_path):
    paths, db, _, copy_id = _library(tmp_path)
    lifecycle = CopyLifecycleService(db, paths.data)
    lifecycle.trash_copy(copy_id)
    canonical = paths.trash / f"{copy_id}.jpg"
    legacy = paths.trash / "legacy-cover.jpg"
    canonical.rename(legacy)
    original = _hash(legacy)
    with db.connect() as conn:
        conn.execute("UPDATE copies SET photo_path=? WHERE id=?", ("trash/legacy-cover.jpg", copy_id))
    paths.migrate_legacy_photos(db)
    assert _path(db, copy_id) == f"trash/{copy_id}.jpg"
    assert _hash(legacy) == original
    assert _hash(canonical) == original
    assert not (paths.photos / f"{copy_id}.jpg").exists()
    assert VerificationService(db, paths.data).verify().ok


def _backup(paths, db):
    return BackupService(db, paths.data, paths.backups, paths.provider_config)


def _rewrite_archive(valid_archive, destination, tmp_path, *, path, extra=None):
    """Rehash a modified disposable snapshot to test relationship checks."""
    with zipfile.ZipFile(valid_archive) as source:
        files = {name: source.read(name) for name in source.namelist() if name != BackupService.MANIFEST}
        manifest = json.loads(source.read(BackupService.MANIFEST))
    database = tmp_path / "archive-database.sqlite3"
    database.write_bytes(files[BackupService.DB_MEMBER])
    with sqlite3.connect(database) as conn:
        conn.execute("UPDATE copies SET photo_path=?", (path,))
    files[BackupService.DB_MEMBER] = database.read_bytes()
    if extra:
        with Image.open(io.BytesIO(files["data/trash/1.jpg"])) as image:
            duplicate = io.BytesIO()
            image.save(duplicate, "JPEG", quality=35)
        files[extra] = duplicate.getvalue()
    manifest["files"] = {name: {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()} for name, data in files.items()}
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
        archive.writestr(BackupService.MANIFEST, json.dumps(manifest))
    return destination


def test_backup_rejects_affected_archive_and_restore_preserves_current_library(tmp_path):
    paths, db, catalog, copy_id = _library(tmp_path)
    lifecycle = CopyLifecycleService(db, paths.data)
    original_hash = _hash(paths.photos / f"{copy_id}.jpg")
    lifecycle.trash_copy(copy_id)
    backups = _backup(paths, db)
    pristine = backups.create_backup()
    assert backups.verify_archive(pristine)[0]
    corrupted = _rewrite_archive(pristine, paths.backups / "affected.zip", tmp_path,
                                 path=f"photos/{copy_id}.jpg", extra=f"data/photos/{copy_id}.jpg")
    archive_hash = _hash(corrupted)
    valid, reason = backups.verify_archive(corrupted)
    assert not valid and ("Trash" in reason or "trash" in reason)
    with pytest.raises(ValueError, match="Backup verification failed"):
        backups.restore_backup(corrupted)
    assert _hash(corrupted) == archive_hash
    _assert_trash(paths, db, copy_id, original_hash)
    assert lifecycle.restore_latest() == copy_id
    recovery = backups.restore_backup(pristine)
    assert backups.verify_archive(recovery)[0]
    _assert_trash(paths, db, copy_id, original_hash)


@pytest.mark.parametrize("wrong_path, extra", [
    ("trash/999.jpg", "data/trash/999.jpg"),
    ("photos/1.jpg", "data/photos/1.jpg"),
    ("trash/1.jpg", "data/photos/1.jpg"),
])
def test_backup_rejects_wrong_identity_directory_or_conflicting_photos(tmp_path, wrong_path, extra):
    paths, db, _, copy_id = _library(tmp_path)
    CopyLifecycleService(db, paths.data).trash_copy(copy_id)
    backups = _backup(paths, db)
    good = backups.create_backup()
    wrong = _rewrite_archive(good, paths.backups / "wrong.zip", tmp_path, path=wrong_path, extra=extra)
    assert not backups.verify_archive(wrong)[0]

def _recover_disposable_copy(paths, copy_id, original_hash, holding):
    """Exercise the documented, explicitly identified defect on a working copy."""
    active = paths.photos / f"{copy_id}.jpg"
    trash = paths.trash / f"{copy_id}.jpg"
    assert active.is_file() and trash.is_file()
    assert _hash(trash) == original_hash
    for photo in (active, trash):
        with Image.open(photo) as image:
            image.verify()
    assert not holding.exists()
    with sqlite3.connect(paths.database) as conn:
        conn.execute("BEGIN IMMEDIATE")
        assert conn.execute("""
            SELECT c.photo_path FROM copies c JOIN trash_entries t ON t.copy_id=c.id
            WHERE c.id=? AND NOT EXISTS (SELECT 1 FROM storage_operations)
        """, (copy_id,)).fetchone() == (f"photos/{copy_id}.jpg",)
        active.rename(holding)
        changed = conn.execute("UPDATE copies SET photo_path=? WHERE id=? AND photo_path=?",
                               (f"trash/{copy_id}.jpg", copy_id, f"photos/{copy_id}.jpg"))
        assert changed.rowcount == 1


@pytest.mark.parametrize("from_archive", [False, True], ids=["library", "archive"])
def test_known_defect_recovery_preserves_originals_and_restores_verified_backup(tmp_path, from_archive):
    paths, db, catalog, copy_id = _library(tmp_path)
    expected = catalog.get_copy_details(copy_id)
    original_hash = _hash(paths.photos / f"{copy_id}.jpg")
    if from_archive:
        CopyLifecycleService(db, paths.data).trash_copy(copy_id)
        backups = _backup(paths, db)
        pristine = backups.create_backup()
        affected = _rewrite_archive(pristine, paths.backups / "affected.zip", tmp_path,
                                    path=f"photos/{copy_id}.jpg", extra=f"data/photos/{copy_id}.jpg")
        preservation = tmp_path / "preservation.zip"
        shutil.copy2(affected, preservation)
        preserved_hash = _hash(preservation)
        assert _hash(affected) == preserved_hash
        valid, reason = backups.verify_archive(preservation)
        assert not valid and "trash" in reason.lower()
        work = AppPaths(tmp_path / "working")
        work.root.mkdir()
        # The trusted test-created archive was checked through CRC, manifest and
        # path validation before its known relationship failure.
        with zipfile.ZipFile(preservation) as archive:
            archive.extractall(work.root)
    else:
        active, trash = _affected(paths, db, copy_id)
        preservation = tmp_path / "preserved"
        shutil.copytree(paths.root, preservation)
        preserved_hash = _hash(preservation / "data" / "bookledger.sqlite3")
        work = AppPaths(tmp_path / "working")
        shutil.copytree(preservation, work.root)
    work.prepare()
    duplicate_hash = _hash(work.photos / f"{copy_id}.jpg")
    assert duplicate_hash != original_hash
    holding = tmp_path / "held-active.jpg"
    # An unconfirmed original must leave both images and the database intact.
    with pytest.raises(AssertionError):
        _recover_disposable_copy(work, copy_id, "unknown", holding)
    assert not holding.exists()
    assert _hash(work.photos / f"{copy_id}.jpg") == duplicate_hash
    assert _hash(work.trash / f"{copy_id}.jpg") == original_hash
    _recover_disposable_copy(work, copy_id, original_hash, holding)
    assert _hash(holding) == duplicate_hash
    work_db = Database(work.database)
    _assert_trash(work, work_db, copy_id, original_hash)
    assert _hash(preservation if from_archive else preservation / "data" / "bookledger.sqlite3") == preserved_hash
    if not from_archive:
        assert _hash(preservation / "data" / "photos" / f"{copy_id}.jpg") == duplicate_hash
        assert _hash(preservation / "data" / "trash" / f"{copy_id}.jpg") == original_hash
    archive = _backup(work, work_db).create_backup()
    target = AppPaths(tmp_path / "restored")
    target.prepare()
    target_db = Database(target.database)
    backups = _backup(target, target_db)
    assert backups.verify_archive(archive)[0]
    backups.restore_backup(archive)
    target.migrate_legacy_photos(target_db)
    _assert_trash(target, target_db, copy_id, original_hash)
    assert CopyLifecycleService(target_db, target.data).restore_latest() == copy_id
    assert _hash(target.photos / f"{copy_id}.jpg") == original_hash
    actual = CatalogService(target_db, target.data).get_copy_details(copy_id)
    for field in ("copy_id", "copy_uuid", "copy_code", "book_id", "title", "status", "sale_history"):
        assert actual[field] == expected[field]
    assert VerificationService(target_db, target.data).verify().ok

@pytest.mark.parametrize("wrong_directory", [False, True])
def test_pending_legacy_migration_respects_trash_membership(tmp_path, wrong_directory):
    paths, db, _, copy_id = _library(tmp_path)
    lifecycle = CopyLifecycleService(db, paths.data)
    lifecycle.trash_copy(copy_id)
    canonical = paths.trash / f"{copy_id}.jpg"
    legacy = paths.trash / "legacy.jpg"
    canonical.rename(legacy)
    original_hash = _hash(legacy)
    staged = paths.photos / ".staging" / "pending.jpg"
    shutil.copyfile(legacy, staged)
    target = (paths.photos if wrong_directory else paths.trash) / f"{copy_id}.jpg"
    with db.connect() as conn:
        conn.execute("UPDATE copies SET photo_path='trash/legacy.jpg' WHERE id=?", (copy_id,))
        conn.execute("INSERT INTO storage_operations(operation,copy_id,source_path,target_path) VALUES('migrate',?,?,?)",
                     (copy_id, staged.relative_to(paths.data).as_posix(), target.relative_to(paths.data).as_posix()))
    staged.rename(target)
    paths.migrate_legacy_photos(db)
    failures = lifecycle.retry_pending_operations()
    assert _hash(legacy) == _hash(target) == original_hash
    if wrong_directory:
        assert len(failures) == 1 and "membership" in failures[0]
        assert _path(db, copy_id) == "trash/legacy.jpg"
        assert not VerificationService(db, paths.data).verify().ok
    else:
        assert failures == ()
        _assert_trash(paths, db, copy_id, original_hash)
