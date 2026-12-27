# BookLedger v2.0.0-rc1 candidate report

**Status:** READY FOR RELEASE CANDIDATE VALIDATION

**Preparation date:** December 27, 2026

**Published stable release:** [v1.2.0](https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.2.0)

The coordinated local candidate contains the intended final version 2.0.0. Its exact payloads are retained for physical validation. The initial checkout was clean on `main`, synchronized with `origin/main` at `5ceb1478c22118427b9c8697fcc0fbc3cd785bcc`. Both corrective blockers had passed [hosted CI run 19](https://github.com/hectordoesgorug/BookLedger/actions/runs/52036742199). Version metadata and documentation changes remain unstaged and uncommitted on that baseline.

## Version and build environment

| Component | Verified configuration |
| --- | --- |
| Desktop | `2.0.0` in the canonical source, editable distribution metadata, FileVersion, ProductVersion and visible footer |
| Android | `2.0.0+4`, `com.bookledger.mobile`; owner confirmed code 3 was the highest previously distributed production build |
| Database | Schema 14 |
| Windows environment | CPython 3.14.6 x64, Tcl/Tk 8.6.15, PyInstaller 6.22.3, hooks-contrib 2026.8 |
| Windows runtime | Pillow 12.3.0, ttkbootstrap 2.2.3, qrcode 8.2, Zeroconf 0.153.0, ifaddr 0.2.0 |
| Other build pins | altgraph 0.17.5, packaging 26.3, pefile 2024.8.26, pywin32-ctypes 0.2.3 |
| Android toolchain | Flutter 3.50.0, Dart 3.14.0, Gradle 9.3.1, AGP 9.1.1, OpenJDK/JBR 25.0.4, Android Build Tools 36.0.0 |
| Kotlin | Declared plugin 2.4.0, resolved 2.4.10; Gradle embedded Kotlin 2.2.21; JVM target 17 |
| Android SDK | min 24, target/compile 36 |

The prescribed pinned dependency set was already present in `build/ci78-venv`. Both existing PyInstaller specs and the existing portable-distribution preparation script were invoked directly with that interpreter. The editable package metadata and the stale source-tree egg-info were refreshed without installing or upgrading dependencies. Flutter resolved the existing lockfile with `--enforce-lockfile`; the lockfile is identical to the baseline. Future Gradle, AGP and Kotlin minimum warnings, deprecated AGP Kotlin configuration, and Java native-access notices remain visible. The release build completed with normal dependency validation enabled.

## Exact staged assets

The staging directory `dist/v2.0.0-rc1/` contains exactly these four publication-intended files. Candidate status is recorded in the containing directory and report. Executable and APK version names and the actual asset filenames use 2.0.0.

| Filename | Bytes | SHA-256 |
| --- | ---: | --- |
| `BookLedger-v2.0.0-Windows-x64-Portable.zip` | 60,298,415 | `3aa872e1be7c5493bf0ad9a80d02fdc36bc5ab63dedbd6395683eca94412aa9d` |
| `BookLedger-v2.0.0-Windows-x64-Fallback.zip` | 61,148,910 | `326ba71d9b6331d3bba08630b895b35e197657e8db49983fc024baba1ccbacea` |
| `BookLedger-v2.0.0-Android.apk` | 70,915,414 | `51d9d271f6afa11abee10326914494cd705c1f1926531073402aff03da794972` |
| `SHA256SUMS.txt` | 314 | `173b0fac1eff0937c069b1947c3c534cd9724bacad70017772b52e17bb3cb550` |

The manifest contains one entry for each of the three payloads. Hashes were generated from the final staged bytes, independently recalculated using PowerShell Get-FileHash, and checked again after smoke tests. The candidate payloads were not rebuilt or replaced after hashing.

## Windows packages

Portable has 75 ZIP entries under `BookLedger/` and contains the one-file executable. Fallback has 1,125 entries under `Fallback/` with the one-folder executable and complete matching `_internal/` runtime. Both PE files report AMD64 (0x8664), PE32+, BookLedger product name, icon resources and version 2.0.0 in fixed and string metadata. The bundled runtime includes Python, Tcl/Tk script resources and DLLs, ttkbootstrap assets, Pillow and the application artwork; the asset bytes matched the tracked artwork. Both include the exact standalone Android APK as `mobile/BookLedger-Android.apk`, original project license, third-party notices, Python and Tcl/Tk license materials, package licenses, privacy notice, Flutter engine license, and replaceable Zeroconf 0.153.0 source and COPYING. No production database, photos, backup, private configuration, diagnostic log, signing material, development fixtures or other protected user data appears in either ZIP.

Both archives passed ZIP CRC checks and the actual application update-archive validator, including safe paths, allowed layout, uncompressed limits and checksum validation. A synthetic eligible stable-release payload constructed from the exact staged filenames and sizes selected the correct Windows assets and checksum manifest for installed 1.2.0. The Android selector passed the corresponding separate test against the exact staged APK and checksum size.

### Fresh-extraction launch

| Package | Process observation | Visible result | Isolated library | Closure |
| --- | --- | --- | --- | --- |
| Portable | Parent PID 1416, Dashboard window PID 36888 | 1280 × 850, Dashboard, original banner/icons, all counters zero, Version 2.0.0 | Schema 14, SQLite integrity ok, zero copies; root config and backups created | Normal close, parent exit 0 |
| Fallback | Parent/window PID 2288 | Same 1280 × 850 Dashboard and Version 2.0.0 | Schema 14, SQLite integrity ok, zero copies; root config and backups created | Normal close, exit 0 |

The launch probe enumerated visible windows for the entire spawned process tree. An initial bounding-rectangle screen capture did not capture the target application. Its unrelated capture was discarded, and both exact ZIPs were extracted again into fresh disposable directories. The final target-window captures were examined and matched the expected initial Dashboard. Evidence is retained in ignored `build/rc92/smoke-portable-recheck/` and `build/rc92/smoke-fallback-recheck/`. No production library was opened. Complete frozen-package upgrade and storage-recovery acceptance, theme/input checks, and higher physical display scaling remain pending.

## Android production APK

The published v1.2.0 APK was downloaded independently and its SHA-256 verified against the published manifest (`73cc232c1bed24cdf40f96b6d8e3b3c62b9ec774d02b9082d1e328db117a0752`). SDK apksigner verified both the published and staged candidate APK with APK Signature Scheme v2, one signer and the identical production certificate SHA-256:

`539e4a74e133604ec420c1d3a19584200e2a926f19f0ba7b4652de0bb7a85f3d`

The first release build failed because the external signing properties referenced a missing keystore path. The existing keystore was supplied and the owner authorized correction of only that external `storeFile` entry; all other property bytes were preserved. The retry succeeded in 268.1 seconds. No signing details were recorded in the repository or candidate packages.

The staged APK reports application ID `com.bookledger.mobile`, version name 2.0.0, version code 4, min SDK 24, target/compile SDK 36, and `arm64-v8a`, `armeabi-v7a` and `x86_64` ABIs. The manifest has no debuggable or test-only declaration, retains the existing non-exported update FileProvider and the unchanged Camera, Internet, network-state, package-scoped dynamic-receiver and REQUEST_INSTALL_PACKAGES permissions. The APK passed CRC, signature and 16 KiB alignment checks (`zipalign -c -P 16 -v 4`). Its 326 ZIP members have the same member layout as the published v1.2.0 APK. The generated `NOTICES.Z` matches the published notice content (103,914 compressed bytes, 1,398,457 expanded bytes); the matching Flutter engine license SHA-256 is `0d5050142d6b4605704d8844fcd5656ac23e718cf8f7d1e41149950da5edb4ef`. The offline Gradle dependency report resolved the release runtime, including Kotlin stdlib 2.4.10, CameraX 1.6.2, ML Kit barcode scanning 17.3.0 and Flutter engine revision `371f77202a73e8dff57a8b3bff75bca55c090aee`. A filtered external artifact view resolved 94 module coordinates with actual artifacts; the textual graph listed 101 non-constraint coordinates including BOMs and multiplatform aliases.

No device was accessed for installation or upgrade. Physical production-signed upgrade, secure pairing continuity, capture/transfer and installer acceptance remain pending.

## Automated regression and remaining gates

| Verification | Result |
| --- | --- |
| Desktop full pinned suite | 764 passed, 2 skipped, 0 failed |
| Focused release, packaging, update, storage and diagnostics | 146 passed, 2 skipped, 0 failed |
| Release version test after metadata refresh | 3 passed |
| All four skipped UI cases | Passed in fresh individual runs (both parametrized download variants were checked) |
| Provider diagnostics independent | 38 passed |
| Flutter full | 169 passed |
| Flutter update/installer | 43 passed |
| Exact candidate Android selector | 1 passed |
| Python compile, pip check, workflow actionlint, Git whitespace | Passed |
| Flutter analysis | Exit 0 under `--no-fatal-infos`; 21 historical informational Material import deprecations, 0 warning/error |
| Dart formatting | 40 files checked, zero changed |
| Flutter lockfile | Identical to baseline |

The full desktop skips were transient Tcl/Tk initialization failures in two existing sidebar geometry cases. The focused suite also skipped two update-page UI cases for transient Tk initialization. The separate runs passed, while the original skip counts remain recorded. Commands, intermediate recovery attempts and precise results are detailed in [TEST_REPORT.md](../TEST_REPORT.md).

**Decision:** Ready for exact-package and physical release-candidate validation. Acceptance must cover frozen-binary data upgrade and recovery with a disposable v1.2.0 library containing Trash, physical Windows scaling, Android upgrade on an authorized test device and native workflows. [Issue #22](https://github.com/hectordoesgorug/BookLedger/issues/22) remains open for post-release positive update verification from installed v1.2.0. Stable publication, tags and Git integration remain separately gated. The exact four staged assets must be preserved through acceptance.
