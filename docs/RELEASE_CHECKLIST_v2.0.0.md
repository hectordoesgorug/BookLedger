# BookLedger v2.0.0 release-readiness checklist

**Current status (2026-12-28): 800-COPY PERFORMANCE CORRECTION UNDER REVIEW. Viewport rendering substantially improves navigation and wheel scrolling. Cold scrollbar jumps retain a loading delay. The existing rc1 packages are historical. Owner review, hosted CI and replacement candidate authorization are pending.**

**Original audit status (2026-12-27): NOT READY — BLOCKERS REQUIRED RESOLUTION.**

The owner accepted desktop visual refinement. This audit evaluated the development source at `7ab8218ed004309e97149f25a0df9c61284ce6fa` on `main`, synchronized with `origin/main`. [Hosted CI run 17](https://github.com/hectordoesgorug/BookLedger/actions/runs/52005599645) succeeded in both jobs. [v1.2.0](https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.2.0) is the latest published stable release. At the audit baseline the version declarations were desktop `1.2.0` and Android `1.2.0+3`.

This checklist records historical readiness evidence and the subsequent candidate preparation. See the [v2.0.0-rc1 candidate report](RELEASE_CANDIDATE_v2.0.0-rc1.md) for exact asset identities. No production device installation was performed. See [TEST_REPORT.md](../TEST_REPORT.md) for commands, results, fixtures and evidence limits.

## 1. Release blockers identified during the readiness audit

### BLOCKER A — Trash integrity on application startup and backup validation

- [x] Correct startup canonicalization in `AppPaths.migrate_legacy_photos` and its interaction with the Trash lifecycle and pending storage operations. The method at the audit baseline iterated all copies and constructed `photos/{id}.jpg` regardless of Trash membership. It ran during ordinary application startup, even without a legacy directory.
- [x] Preserve already-canonical active and trashed copies, including their photo bytes, stable identities, Trash metadata and sale histories. Review pending operations and provide a non-destructive recovery procedure for affected copies and archives; preserve both files when their relationship or contents are ambiguous.
- [x] Correct or explicitly recover inconsistent archived active/Trash photo relationships in isolated archive staging. `BackupService._validate_staged` previously accepted any safe referenced photo under `photos/` or `trash/` if present, without checking Trash membership or canonical path agreement.
- [x] Add regressions covering trash → close → startup → database verification → Undo Delete, legacy photo migration, affected-copy recovery, and rejection or authorized recovery of an inconsistent snapshot. Verify pristine v1.2.0 backups and post-repair backup/restore, and run the full pinned desktop suite.
- [x] Hosted CI for the corrective commit passed in [run 19](https://github.com/hectordoesgorug/BookLedger/actions/runs/52036742199).

**Evidence:** a fixture made with the exact published v1.2.0-tagged source contained five physical copies (including one in Trash), a valid backup, photographs, two sale records, settings and a poster. The current service layer could open and restore the pristine fixture, preserving records and media. The actual application startup then changed the correctly trashed copy's stored path from `trash/{id}.jpg` to `photos/{id}.jpg` and left both photographs and the Trash entry. Database verification reported a noncanonical trashed-copy path and two unreferenced files. Undo Delete raised `FileExistsError` for the unexpected active photo. The archive verifier accepted the affected snapshot, and a restore of that snapshot reproduced the invalid library. Restoring a pristine pre-startup archive returned a valid library at the service level.

The defect was independently reproduced using both the pre-correction development source and v1.2.0-tagged source. Files and records used in the reproductions are disposable. No production data repair was attempted.

### BLOCKER B — Provider diagnostic regression coverage

- [x] Correct the diagnostic Tk fixture in `tests/test_provider_diagnostic.py` to inspect the actual Tk library (`tk_library`) rather than the Tcl runtime directory from `info library`. Keep genuine runtime initialization failures separately identified.
- [x] Bring the outdated Settings harness and assertions into agreement with the current application. The original probe failed because `SettingsHarness` lacks `_mousewheel_router`; subsequent harness behavior and coverage need review against current Settings requirements.
- [x] Make the deadline and late-result tests deterministic by injecting a provider/network outcome. The earlier deadline test called the live Archive.org adapter but expected a DNS error; the live lookup succeeded in this audit. A separately mocked DNS failure at the same boundary passed the original assertion.
- [x] Reconcile the contradictory unexpected-result expectations: the current diagnostic contract and its pure test specify **Invalid response**, while an older UI test expected **Lookup error** for the same failure kind. Preserve meaningful failure and control recovery assertions.
- [x] Execute the corrected diagnostic suite and full pinned desktop regression without the erroneous fixture skip. Investigate actual environment skips.
- [x] Hosted CI for the corrected diagnostic regression passed in run 19.

**Evidence:** both unmodified full suites passed 732, skipped 19 and failed 0. In an ignored copy of the diagnostic test with only the fixture path corrected, 34 passed, 3 failed and 1 skipped. The remaining provider-change case passed separately in a fresh process. The three failures described above are test infrastructure/expectation defects, with no corresponding application failure demonstrated. The tracked tests were left unchanged for a separately authorized correction.

### Corrective regression evidence

Corrections were implemented from clean commit `0d6a37ca6b3b178baed3a8b7205a60e0e02ca570` on `main`, with [hosted CI run 18](https://github.com/hectordoesgorug/BookLedger/actions/runs/52033883464) passing before the changes. Commit `5ceb1478c22118427b9c8697fcc0fbc3cd785bcc` contains both corrections; run 19 completed successfully.

- **Blocker A, resolved:** startup uses authoritative Trash membership and skips journaled copies for existing storage recovery. Valid managed photo bytes and identities survive actual startup, Undo Delete and restart. The shared verifier rejects inconsistent paths and conflicting counterpart photos. The pristine v1.2.0 archive restores successfully. Both prior affected audit archives were rejected and recovered only on isolated copies, retaining original archive hashes and comparing all fixture tables and managed media to the pristine source. See [Trash photo recovery](TRASH_PHOTO_RECOVERY.md).
- **Blocker B, resolved:** the diagnostic fixture reads `tk_library` and reuses one Tk interpreter. The Settings test opens the real application in an isolated process, deadline outcomes are injected, and unexpected responses match the established Invalid response contract. All 38 diagnostic tests passed independently and in the full run.
- **Full pinned desktop suite:** 764 passed, 2 skipped, 0 failed. All 15 new storage-integrity tests passed. The two skips were existing unrelated geometry tests with transient Tk resource initialization failures. Both passed individually in fresh processes; the full-run skip count remains unchanged. The exact counts, independent checks and limitations are in [TEST_REPORT.md](../TEST_REPORT.md).
- **Gate:** corrective regressions and hosted CI were accepted. Exact release-candidate packaging and physical validation follow.

## 2. Baseline and environment

- [x] Verified clean initial tree, empty index, exact local/remote commit and hosted CI run.
- [x] Checked desktop canonical version and dynamic Windows version metadata; Android package remains `com.bookledger.mobile`.
- [x] Confirmed supported CPython 3.14.6 x64, SQLite schema 14, Tcl/Tk 8.6.15.
- [x] Confirmed matching isolated Windows dependency set and dependency consistency. Active `.venv` differs from the build pins for six packages; the existing isolated verification environment matches all eleven pins. Prepare the build environment prescribed by the script before packaging.
- [x] Confirmed Flutter 3.50.0, Dart 3.14.0, Gradle 9.3.1 and Java 25.0.4 (Android Studio JBR), Android SDK/build-tools 36.0.0 and ADB availability. Java and ADB are outside the default shell PATH. Gradle source declares AGP 9.1.1/Kotlin plugin 2.4.0 and JVM target 17. Verify resolved plugin versions at candidate build.
- [x] Confirmed existing CI workflow, dependency lock and pinned requirements. Python compilation, dependency checks, actionlint and Git whitespace check completed.

## 3. Verification evidence

| Area | Current evidence | Remaining disposition |
| --- | --- | --- |
| Desktop | Original audit: 732 passed, 19 skipped on both environments; corrective pinned suite: 764 passed, 2 skipped, 0 failed; diagnostics 38 passed | Hosted CI 19 passed; remaining intermittent Tk initialization skips documented |
| Catalog, acquisition, sales, reporting | Disposable regression coverage, including authenticated localhost capture batches, copy identity, ordinals, valuation, voids and currency | RC validation on exact frozen binaries |
| Backup, storage | The original audit reproduced the startup and archive defect; the corrective regression verified current-source startup/Undo Delete, pristine v1.2.0 restore, rejection and isolated recovery of the affected archives | Exact candidate package upgrade/restore validation |
| Poster, preferences | Native active-only library startup and subsequent restart retained settings, photo hashes and byte-identical poster output | RC validation on exact packages |
| Visual and input | Owner acceptance recorded; 12 targeted native captures at 96 physical DPI, 1280×850, 1000×650, 960×700 forms, both sidebar configurations. Enabled and disabled native menu hover observed, including `(Current)` marker; Ctrl+F, modal Escape and focus restoration verified. All ten combinations also covered by the main-page regression and prior visual review | RC validation for physical 125/150/175/200% scaling with owner coordination and exact package |
| Providers | Open Library retrieved metadata; Archive.org and Booktopia had partial/missing results and successful samples; Google Books keyless lookup rate-limited; absent Hardcover/Bigbook credentials correctly classified. Existing fallback and manual-value tests passed | Diagnostic automated blocker corrected locally in the corrective regression; live provider availability and credentialed checks are non-blocking limitations |
| Android | Enforced lockfile resolved; all 169 Flutter tests passed; 40 files formatted with zero changes; analysis exit 0 under `--no-fatal-infos`, 21 informational Material import deprecations | RC validation on isolated physical device and exact production-signed APK; infos are non-blocking |
| Update system | Automated Windows/Dart selection, download, checksum and installer-interface tests passed; synthetic exact v2.0.0 names accepted on both platforms; live latest-release check returned v1.2.0 | POST-RELEASE positive native update from v1.2.0; Issue #22 remains open |

Prior visual evidence includes 62 native screenshots at 96 DPI and simulated Tk scaling 1.33, 1.67 and 2.0. Those simulations do not constitute physical Windows display scaling verification.

## 4. Release candidate prerequisites and validation

The completed packaging checks below record the historical rc1 checkpoint. Repeat the applicable package verification against the separately authorized replacement candidate.

- [x] **Version identity:** desktop and Android version name `2.0.0`, canonical version assertions and actual package metadata verified. Android code `4` is greater than the owner-confirmed highest distributed code `3`. Application ID remains `com.bookledger.mobile`.
- [x] **Windows toolchain:** build through the existing one-file and one-folder PyInstaller specs and portable-distribution preparation script using the existing isolated environment matching all eleven Windows pins. Tk/ttkbootstrap, application assets, required package licenses and replaceable Zeroconf verified.
- [x] **Windows packaging and smoke:** exact Portable and Fallback ZIPs passed archive validation, clean extraction, visible Dashboard launch, version presentation, isolated writable paths, media/resource checks and normal closure.
- [ ] **Windows full candidate acceptance:** cataloging, poster, data upgrade and recovery, update instructions, input/visual behavior, and physical display scaling on the exact accepted replacement packages.
- [x] **Android exact candidate:** production signing certificate matches independently verified v1.2.0. Application ID, version code 4, SDKs, ABIs, release flags, permissions, generated notices and Flutter-engine license verified. APK CRC and 16 KiB alignment passed.
- [ ] **Physical Android validation:** install only on a separately authorized test device, preserving existing sign-compatible installation data. Test QR/manual pairing, authenticated reconnect, single/bulk/no-ISBN captures, camera/scanner, correct acknowledgments, retry/interruption, settings and secure pairing continuity. Android capture queues remain session-only.
- [ ] **Data upgrade:** after the blocker corrections, perform exact frozen-package startup and recovery against a disposable v1.2.0 library containing Trash and backup archives, verifying media, settings, IDs, sales and relationships. Retain the pre-upgrade recovery archive.
- [x] **Coordinated assets:** prepare, inspect and compute SHA-256 from the final bytes of the following three payloads. Write one matching entry per filename to `SHA256SUMS.txt` and check sizes, ZIP CRC/layout and APK signature independently. The exact staged names and sizes match both current updater parsers. Independently recalculated SHA-256 values match the [candidate report](RELEASE_CANDIDATE_v2.0.0-rc1.md#exact-staged-assets).

| Asset |
| --- |
| `BookLedger-v2.0.0-Windows-x64-Portable.zip` |
| `BookLedger-v2.0.0-Windows-x64-Fallback.zip` |
| `BookLedger-v2.0.0-Android.apk` |
| `SHA256SUMS.txt` |

- [ ] **Publication approval:** reconcile README, Changelog and release notes with the authorized final version and exact assets; retain historical release records. Publish only after reviewed candidate acceptance and separate authorization.
- [ ] **POST-RELEASE:** perform [Issue #22](https://github.com/hectordoesgorug/BookLedger/issues/22) native verification initiated from installed v1.2.0 after an eligible stable release exists. Exercise discovery, release notes, correct asset, download verification and failures, Windows manual replacement, and Android installer handoff/confirmation/cancellation. Keep the issue open until reviewed.

## 5. Open backlog

The following open issues were verified on GitHub.

| Issue | Classification | Disposition |
| --- | --- | --- |
| [#1 Responsive desktop layouts](https://github.com/hectordoesgorug/BookLedger/issues/1) | RC VALIDATION | Exact package geometry, input and physical scaling; broader design work remains deferred |
| [#2 Metadata provider reassessment](https://github.com/hectordoesgorug/BookLedger/issues/2) | NON-BLOCKING | Provider availability and additional-provider research remain deferred; diagnostic test blocker is tracked separately here |
| [#4 Optional photo background removal](https://github.com/hectordoesgorug/BookLedger/issues/4) | NON-BLOCKING | Deferred |
| [#9 Desktop batch metadata](https://github.com/hectordoesgorug/BookLedger/issues/9) | NON-BLOCKING | Deferred; mobile batch capture is implemented |
| [#10 Backup merge](https://github.com/hectordoesgorug/BookLedger/issues/10) | NON-BLOCKING | Deferred; restore replaces the library |
| [#11 Catalog rendering performance](https://github.com/hectordoesgorug/BookLedger/issues/11) | OPEN — PERFORMANCE REVIEW | Viewport rendering measured with 800 copies. Settled native captures render correctly; cold jump loading and native input latency remain acceptance considerations. |
| [#14 AI-assisted metadata fallback](https://github.com/hectordoesgorug/BookLedger/issues/14) | NON-BLOCKING | Deferred research |
| [#18 Multiple copy photos and issue details](https://github.com/hectordoesgorug/BookLedger/issues/18) | NON-BLOCKING | Deferred data-model and workflow decision |
| [#20 SRP sourcing](https://github.com/hectordoesgorug/BookLedger/issues/20) | NON-BLOCKING | Currency support shipped; automated physical-edition SRP sourcing remains unresolved |
| [#21 CustomTkinter feasibility](https://github.com/hectordoesgorug/BookLedger/issues/21) | NON-BLOCKING | Deferred exploration |
| [#22 Native updater validation](https://github.com/hectordoesgorug/BookLedger/issues/22) | POST-RELEASE | Requires a later eligible published stable release |

## Decision

Both original blocker corrections passed local regression and hosted CI 19. Coordinated rc1 preparation and smoke tests passed before the pre-release performance corrections.

- [ ] Review the 50-copy and 800-copy performance results, including remaining cold-scrollbar-jump latency, in [TEST_REPORT.md](../TEST_REPORT.md).
- [ ] Accept the corrected source and establish passing hosted CI.
- [ ] Separately authorize a replacement candidate containing the accepted source. Preserve all four rc1 files and their recorded hashes.
- [ ] Complete frozen-package and physical acceptance on the exact replacement assets before publication approval.
