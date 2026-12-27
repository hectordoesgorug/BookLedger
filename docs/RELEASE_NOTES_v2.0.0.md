# BookLedger v2.0.0 — Draft release notes

**Status:** Local release candidate awaiting package validation. v1.2.0 remains the latest published stable release.

BookLedger v2.0.0 redesigns the Windows desktop experience while retaining the existing offline-first library and Android capture workflow.

## Desktop changes

- Redesigned Dashboard with responsive counters, quick actions, recent cover cards and acquisition summaries.
- Improved Catalog presentation with consistent cover cards, genre badges, copy ordinals and Copy IDs. Inventory retains a sortable table.
- Responsive page and form layouts, collapsible navigation, improved global search and keyboard focus handling.
- Light and Dark appearance with five selectable accent colors (Teal, Blue, Purple, Amber and Rose).
- Themed dialogs, context menus and standardized panels throughout Settings, reports, acquisition workflows, About and Update.
- Improved Poster Setup controls, metadata diagnostics and Mobile App Setup navigation.
- Corrected startup Trash photo integrity. Canonical active and trashed photographs retain their bytes, and Undo Delete restores the original managed image.
- Strengthened archive verification of copy identity, photo paths and Trash membership. A [recovery procedure](TRASH_PHOTO_RECOVERY.md) is available for libraries affected by the earlier defect.
- Corrected provider diagnostic regression coverage, including actual Settings integration and deterministic deadline outcomes.

## Android companion

The companion version is `2.0.0+4`. Pairing, camera and scan behavior, session-only capture queues, networking, transfer and update installation retain the existing functionality. The application ID remains `com.bookledger.mobile`.

## Compatibility

Desktop database schema remains 14. Back up the library before replacing Windows program files. For Portable, preserve the existing data and configuration and replace the executable. For Fallback, replace the executable and matching `_internal/` directory together. If verification identifies the earlier Trash defect, preserve the entire portable folder and follow the recovery procedure before attempting an ordinary backup or restore.

Android upgrades require the existing production signing identity and a higher version code. Send pending captures before installing an update. Windows installation remains manual, and Android continues to require user approval in its system installer.

## Validation status

Source-level storage and provider diagnostic blockers were corrected before candidate preparation. Hosted CI run 19 passed on the corrected baseline. Exact package functional acceptance, physical Windows scaling, signed Android upgrade and device workflows remain pending candidate validation. Positive native updater discovery from installed v1.2.0 remains [Issue #22](https://github.com/hectordoesgorug/BookLedger/issues/22) after a later stable release is published.

See the [v2.0.0 checklist](RELEASE_CHECKLIST_v2.0.0.md) and [candidate report](RELEASE_CANDIDATE_v2.0.0-rc1.md) for artifact identity and verification.
