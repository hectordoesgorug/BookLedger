# Recover a library affected by the startup Trash photo defect

This developer-assisted procedure applies to the specific defect reproduced in v1.2.0 and the pre-correction development source. A retained copy is in Trash according to `trash_entries`, its database photo reference points to `photos/{id}.jpg`, and both the active-location JPEG and the original `trash/{id}.jpg` exist. The stray active JPEG may have been recompressed. The corrected source refuses ambiguous migration and rejects affected backups.

## Preserve the data first

1. Close all BookLedger instances using the library and suspend synchronization or other writes. Make two independent copies of the entire portable folder, including its data tree, SQLite files, configuration, root assets, posters and backups. Keep the first copy as a preservation copy. Perform the investigation on the second working copy only. Use a new external holding folder for conflicting photographs.
2. An affected library may be unable to create a verified BookLedger backup. Use the filesystem preservation copy before opening the corrected application or attempting Restore Backup. Keep any original ZIP unchanged and record its SHA-256.
3. For a trusted affected archive, copy the ZIP first. In a separate empty scratch library, use the corrected `BackupService.verify_archive` to check the copied ZIP. Proceed only if it reports the specific active/Trash relationship failure after archive path, CRC and manifest checks. A checksum, path, schema, SQLite or other failure requires separate investigation. Extract the trusted copy into a new empty working folder. The snapshot layout contains `data/bookledger.sqlite3`, managed `data/` files and `config.json`. The archive's `posters/` corresponds to root `posters/` and `application_assets/` corresponds to root `assets/`; retain these in their appropriate locations without overwriting files. Keep the archive and all raw extracted files as preservation evidence. Never activate the affected ZIP through ordinary Restore Backup.

From a source checkout with the pinned Windows environment activated, run the following in a Python interpreter with `PYTHONPATH` set to the checkout's `src` directory. Replace both example paths with absolute paths in the isolated recovery area. The scratch directory must be new.

```python
from pathlib import Path
from bookledger.db.database import Database
from bookledger.paths import AppPaths
from bookledger.services.backups import BackupService

root = Path(r"<new empty scratch directory>")
archive = Path(r"<copied affected ZIP>")
assert root.is_absolute() and not root.exists()
assert archive.is_absolute() and archive.is_file()
root.mkdir()
paths = AppPaths(root)
paths.prepare()
db = Database(paths.database)
service = BackupService(db, paths.data, paths.backups, paths.provider_config)
print(service.verify_archive(archive))
```

## Identify and confirm the defect

Use a read-only SQLite connection to the working copy (for example, Python's standard `sqlite3` module with URI mode `ro`). Execute:

```sql
SELECT c.id, c.copy_uuid, c.copy_code, c.book_id, c.status,
       c.photo_path, t.deleted_at, t.original_status
FROM copies c
JOIN trash_entries t ON t.copy_id = c.id
ORDER BY c.id;

SELECT id, operation, copy_id, source_path, target_path, state
FROM storage_operations;
```

A valid trashed copy has a reference to `trash/{id}.jpg` and no same-ID active photo. A valid active copy has no Trash entry, references `photos/{id}.jpg` and has no same-ID Trash photo. Leave these copies alone. If storage operations are pending, preserve the journal and assess the existing Retry Recovery workflow on the working copy before pursuing this procedure. A conflicting migration journal must be reviewed by a developer.

For each suspected affected copy, inspect both JPEGs in the working copy, confirm both are readable, and record their sizes and SHA-256 values (PowerShell `Get-FileHash -Algorithm SHA256 -LiteralPath <path>`). Confirm the Trash photo is the original from a trusted pre-fault backup/hash or documented provenance of the specific defect. Visual inspection can supplement provenance. Equal hashes are not required. If either file is missing, the copy identities disagree, or the original cannot be identified confidently, stop and retain both files and the untouched preservation copy.

## Repair the confirmed working copy

Only a confirmed copy matching the known defect is eligible. On the working copy, with all application processes closed, move the unexpected active photo to a new unique filename in the external holding folder. Verify the moved file's hash equals its recorded hash. Keep the original Trash JPEG in place. Do not delete either image. Use a holding destination that does not already exist and confirm the move succeeded before changing the reference.

In an explicit SQLite transaction, recheck the selected copy and its Trash metadata. Bind `:copy_id` to that specific ID and `:old_path` / `:new_path` to its exact `photos/{id}.jpg` / `trash/{id}.jpg` paths. Use a parameterized SQL client.

```sql
BEGIN IMMEDIATE;
SELECT c.id, c.photo_path, t.original_status
FROM copies c
JOIN trash_entries t ON t.copy_id = c.id
WHERE c.id = :copy_id AND c.photo_path = :old_path
  AND NOT EXISTS (SELECT 1 FROM storage_operations);

UPDATE copies
SET photo_path = :new_path
WHERE id = :copy_id AND photo_path = :old_path
  AND EXISTS (SELECT 1 FROM trash_entries t WHERE t.copy_id = copies.id)
  AND NOT EXISTS (SELECT 1 FROM storage_operations);

SELECT changes();
```

Commit only if the selected row is exactly the identified copy and the update changed exactly one row. Otherwise roll back. If any step fails, retain the preservation copy, the working files and the holding file. Start a new working copy from the preservation copy for another attempt. No other SQLite row needs to be changed.

## Verify before any use

1. Open the repaired isolated library using the corrected source. Use Settings → Storage and Backup → Verify Database. Resolve unexpected errors before continuing.
2. Use Back Up Now to produce a new verified archive. Retain the original archive and holding files. In a second clean disposable library use Restore Backup with the newly created archive. Restart and run Verify Database.
3. Test Undo Delete on the restored disposable library, verify the restored photo hash, restart again and verify integrity. Compare copy ID, code, UUID, bibliographic relationship, Trash metadata before Undo Delete, restored status and sales/void history against preservation records. Keep the newly verified archive with the Trash state.
4. Production-library replacement or repair requires separate review and authorization. Preserve the original data and affected archive even after successful recovery.

The procedure has been exercised through isolated library and archive fixtures with differing JPEG bytes, including rejection of an unconfirmed original and verified backup/restore after repair. It requires a confirmed original and a library with no unresolved storage operations. It cannot establish the provenance of a previously missing photo, reconcile arbitrary inconsistent data, or recover changes absent from the preserved files.
