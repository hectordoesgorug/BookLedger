from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppPaths:
    """Resolve all writable paths beneath the portable application root."""

    root: Path | None = None

    def __post_init__(self):
        if self.root is None:
            resolved = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[2]
            object.__setattr__(self, "root", resolved)
        else:
            object.__setattr__(self, "root", Path(self.root).resolve())

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def database(self) -> Path:
        return self.data / "bookledger.sqlite3"

    @property
    def photos(self) -> Path:
        return self.data / "photos"

    @property
    def trash(self) -> Path:
        return self.data / "trash"

    @property
    def assets(self) -> Path:
        return self.data / "assets"

    @property
    def poster_background_fallback(self) -> Path:
        return self.data / "poster_backgrounds"

    @property
    def posters(self) -> Path:
        return self.data / "posters"

    @property
    def logs(self) -> Path:
        return self.data / "logs"

    @property
    def log_file(self) -> Path:
        return self.logs / "bookledger.log"

    @property
    def backups(self) -> Path:
        return self.root / "backups"

    @property
    def user_config(self) -> Path:
        return self.assets

    @property
    def google_books_config(self) -> Path:
        return self.assets / "google_books.json"

    @property
    def provider_config(self) -> Path:
        return self.root / "config.json"

    @staticmethod
    def provider_config_fallback() -> Path:
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / "BookLedger" / "config.json"
        return Path.home() / ".config" / "BookLedger" / "config.json"

    @property
    def legacy_data(self) -> Path:
        return self.root / "BookLedger_Data"

    def prepare(self) -> None:
        """Migrate legacy files before the application can create a fresh database."""
        # A failed process may have stopped during a multi-component restore.
        # Roll it back before SQLite or configuration initialization can observe it.
        from bookledger.services.backups import BackupService

        BackupService.recover_interrupted_restore(self.root)
        legacy_db = self.legacy_data / "bookledger.sqlite3"
        if self.database.exists() and legacy_db.exists():
            raise RuntimeError(
                f"Both portable and legacy databases exist. Resolve the conflict before starting: {self.database} and {legacy_db}"
            )
        for folder in (self.data, self.photos, self.trash, self.assets, self.posters, self.logs, self.backups):
            folder.mkdir(parents=True, exist_ok=True)
        # Retire only the obsolete empty folder. Non-empty installations remain
        # readable by PosterService and are included in backups until migrated.
        try:
            self.poster_background_fallback.rmdir()
        except OSError:
            pass
        if legacy_db.exists():
            self._migrate_legacy(legacy_db)
        # Prove the selected writable root is writable now, with a managed probe.
        probe = self.data / ".write-test"
        try:
            probe.write_bytes(b"")
            probe.unlink()
        except OSError as exc:
            raise RuntimeError(f"BookLedger cannot write to its data folder {self.data}: {exc}") from exc

    @staticmethod
    def _profile_google_books_config() -> Path | None:
        local_app_data = os.environ.get("LOCALAPPDATA")
        return Path(local_app_data) / "BookLedger" / "google_books.json" if local_app_data else None

    def _migrate_legacy(self, legacy_db: Path) -> None:
        """Copy and validate the old tree; keep it intact as a recovery source."""
        temp_root = Path(tempfile.mkdtemp(prefix=".bookledger-migration-", dir=self.data.parent))
        staged_db = temp_root / "bookledger.sqlite3"
        installed_files: list[Path] = []
        installed_backup_files: list[Path] = []
        try:
            source = sqlite3.connect(legacy_db)
            target = sqlite3.connect(staged_db)
            try:
                source.backup(target)
                target.commit()
            finally:
                target.close()
                source.close()
            for name in ("photos", "trash", "assets", "poster_backgrounds", "backups"):
                origin = self.legacy_data / name
                if origin.exists():
                    shutil.copytree(origin, temp_root / name, dirs_exist_ok=True)
            check = sqlite3.connect(staged_db)
            try:
                result = check.execute("PRAGMA integrity_check").fetchone()
                if not result or result[0] != "ok":
                    raise RuntimeError(f"Legacy database failed integrity verification: {result[0] if result else 'no result'}")
                foreign = check.execute("PRAGMA foreign_key_check").fetchall()
                if foreign:
                    raise RuntimeError(f"Legacy database has {len(foreign)} foreign-key violation(s); source was left untouched.")
            finally:
                check.close()
            # Only install into empty destinations. A pre-existing partial data tree
            # is not silently overwritten; it may need manual recovery.
            if self.database.exists() or any(
                path.exists() and any(path.iterdir()) for path in (self.photos, self.trash, self.assets)
            ):
                raise RuntimeError("Legacy migration found existing portable data files. Resolve the destination conflict before starting.")
            self.database.parent.mkdir(parents=True, exist_ok=True)
            for name in ("photos", "trash", "assets", "poster_backgrounds"):
                staged = temp_root / name
                if staged.exists():
                    for item in staged.rglob("*"):
                        if not item.is_file():
                            continue
                        relative = item.relative_to(staged)
                        destination = self.data / name / relative
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(item, destination)
                        installed_files.append(destination)
                else:
                    (self.data / name).mkdir(exist_ok=True)
            legacy_backups = temp_root / "backups"
            if legacy_backups.exists():
                for backup in legacy_backups.iterdir():
                    target = self.backups / backup.name
                    if target.exists():
                        target = self.backups / f"legacy-{datetime.now():%Y%m%d%H%M%S}-{backup.name}"
                    if backup.is_dir():
                        shutil.copytree(backup, target)
                    else:
                        shutil.copy2(backup, target)
                    installed_backup_files.extend(target.rglob("*") if target.is_dir() else [target])
            staged_db.replace(self.database)
            # Verify the installed copy as well. The legacy source is intentionally
            # retained so migration never destroys the only recoverable source.
            verify = sqlite3.connect(self.database)
            try:
                result = verify.execute("PRAGMA integrity_check").fetchone()
                if not result or result[0] != "ok":
                    raise RuntimeError("Migrated database failed final verification; legacy source remains available.")
            finally:
                verify.close()
        except Exception:
            # Remove only files installed by this migration; keep source and backups.
            if self.database.exists():
                self.database.unlink()
            for item in reversed(installed_files + installed_backup_files):
                try:
                    if item.is_file():
                        item.unlink()
                except OSError:
                    pass
            raise
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    def migrate_legacy_photos(self, db) -> None:
        """Canonicalize old referenced photos only after their bytes are copied safely."""
        from bookledger.services.photos import PhotoService, canonical_photo_reference, managed_photo_error

        photo_service = PhotoService(self.photos, self.trash)
        data = self.data.resolve()
        with db.operation_guard():
            with db.connect() as conn:
                rows = conn.execute("""
                    SELECT c.id,c.photo_path,
                           EXISTS(SELECT 1 FROM trash_entries t WHERE t.copy_id=c.id) AS trashed,
                           EXISTS(SELECT 1 FROM storage_operations o WHERE o.copy_id=c.id) AS pending
                    FROM copies c ORDER BY c.id
                """).fetchall()

            # Check every unjournaled copy before changing any legacy reference.
            # Pending file moves may legitimately have only their destination.
            canonical_owners = {
                data / canonical_photo_reference(row["id"], trashed=bool(row["trashed"])): row["id"]
                for row in rows
            }
            migrations = []
            for row in rows:
                if row["pending"]:
                    continue
                copy_id = int(row["id"])
                trashed = bool(row["trashed"])
                expected = canonical_photo_reference(copy_id, trashed=trashed)
                target = data / expected
                opposite = data / canonical_photo_reference(copy_id, trashed=not trashed)
                if opposite.exists() or opposite.is_symlink():
                    raise RuntimeError(
                        f"Copy ID {copy_id} has an unexpected {'active' if trashed else 'Trash'} photo; "
                        "preserve all files and review the Trash/photo recovery procedure."
                    )
                if row["photo_path"] == expected:
                    error = managed_photo_error(data, copy_id, expected, trashed=trashed)
                    if error:
                        raise RuntimeError(error)
                    continue
                raw = Path(str(row["photo_path"]))
                source = (raw if raw.is_absolute() else data / raw).resolve()
                folder = target.parent
                if folder.resolve() != folder or not source.is_relative_to(folder):
                    raise RuntimeError(
                        f"Copy ID {copy_id} references a photo outside its {'Trash' if trashed else 'active'} "
                        f"managed directory: {row['photo_path']!r}. Preserve files and review recovery."
                    )
                if not source.is_file():
                    raise RuntimeError(f"Copy ID {copy_id} references a missing legacy photo: {source}")
                if source in canonical_owners and canonical_owners[source] != copy_id:
                    raise RuntimeError(f"Copy ID {copy_id} references another copy's canonical photo: {source}")
                if target.resolve() != target or ((target.exists() or target.is_symlink()) and source != target):
                    raise RuntimeError(f"Cannot migrate Copy ID {copy_id}; conflicting canonical photo: {target}")
                migrations.append((copy_id, trashed, expected, source, target))

            for copy_id, trashed, expected, source, target in migrations:
                if source == target:
                    # An old absolute or differently spelled path already refers
                    # to the canonical file. Normalize only the reference.
                    with db.connect() as conn:
                        conn.execute("UPDATE copies SET photo_path=? WHERE id=?", (expected, copy_id))
                    continue
                staged = photo_service.stage_legacy_photo(source)
                with db.connect() as conn:
                    conn.execute("INSERT INTO storage_operations(operation,copy_id,source_path,target_path,state) VALUES('migrate',?,?,?,'prepared')",
                                 (copy_id, staged.relative_to(data).as_posix(), expected))
                photo_service.install(copy_id, staged, trashed=trashed)
                with db.connect() as conn:
                    conn.execute("UPDATE copies SET photo_path=? WHERE id=?", (expected, copy_id))
                    conn.execute("DELETE FROM storage_operations WHERE operation='migrate' AND copy_id=?", (copy_id,))

    def finalize_legacy_migration(self) -> Path | None:
        """Retain the verified legacy tree under a recovery name to prevent reimport."""
        if not self.legacy_data.exists():
            return None
        destination = self.root / "BookLedger_Data.migrated"
        if destination.exists():
            destination = self.root / f"BookLedger_Data.migrated-{datetime.now():%Y%m%d%H%M%S}"
        self.legacy_data.replace(destination)
        return destination
