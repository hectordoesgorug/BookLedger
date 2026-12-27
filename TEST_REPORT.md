## v1.2.0-rc1 candidate verification — November 21, 2026

The desktop release version is `1.2.0`; Android is `1.2.0+3`. The full results and staged artifact hashes are in the [v1.2.0 candidate report](docs/RELEASE_CANDIDATE_v1.2.0-rc1.md). The published v1.1.0 packages and production phone installation were not changed.

- `.venv\Scripts\python.exe -m pytest -q -rs` — **676 passed, 18 skipped, 0 failed**. Tcl/Tk `init.tcl` and `ttk/sizegrip.tcl` runtime files are missing for the skipped display tests.
- `.venv\Scripts\python.exe -m pytest tests\test_updates.py tests\test_update_download.py tests\test_update_archive.py tests\test_release_version.py tests\test_portable_packaging.py tests\test_uuid_backup_restore.py tests\test_currency.py -q -rs` — **94 passed, 1 skipped, 0 failed**. The skipped Tk update-page test cannot load `tk.tcl`.
- `tests\test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable` — **1 passed in each of five separate runs** at the exact `960×700` requirement.
- `tests\test_release_version.py` — **3 passed**. The local editable package metadata was refreshed from 1.1.0 to 1.2.0 after the initial full run exposed stale environment metadata and a file-version expectation still set to 1.1.0.
- `.venv\Scripts\python.exe -m compileall -q src tests`, `.venv\Scripts\python.exe -m pip check`, the pinned isolated Windows build environment's `pip check`, and `git diff --check` — **passed**.
- From `mobile/`, `flutter test --reporter expanded` — **169 passed, 0 failed, 0 skipped**.
- From `mobile/`, `flutter test test\update_service_test.dart test\update_check_action_test.dart --reporter expanded` — **43 passed, 0 failed, 0 skipped**.
- From `mobile/`, `flutter analyze` — **21 informational `package:flutter/material.dart` deprecations, no warnings or errors, exit 1**. These are SDK import notices; no Dart sources changed for the release version update.
- From `mobile/`, `dart format --output=none --set-exit-if-changed lib test` — **40 files, 0 changed**.
- Android `flutter build apk --debug --no-pub` — **passed** from an isolated project copy after `flutter pub get` created its generated package configuration. The first copied-tree attempt lacked `.dart_tool/package_config.json` and did not reach compilation.
- Android `flutter build apk --release --no-pub` — **passed**, 401.9 seconds, with external production signing configuration. The candidate certificate matches the published v1.1.0 APK.

The first full desktop run during version changes had **673 passed, 19 skipped, and 2 failed** because test expectations and installed editable metadata still described v1.1.0. Those causes were corrected before the final full run. The first Fallback packaging smoke test exposed a staging error with the required `_internal/` layout; it was corrected, and fresh extractions of both final packages then launched the v1.2.0 Dashboard and closed normally. The Android runtime dependency report initially hit the release-signing guard because the task name contains `releaseRuntimeClasspath`; rerunning with the external signing configuration resolved the graph without printing or moving credentials. The final graph and notice findings are recorded in `THIRD_PARTY_NOTICES.md`.

Flutter 3.50.0 / Dart 3.14.0, Gradle 9.3.1, AGP 9.1.1, JBR/Java 25.0.4, Build Tools 36.0.0, and Kotlin compiler 2.4.10 were observed. `settings.gradle.kts` declares Kotlin plugin 2.4.0; Gradle's loaded Kotlin plugin classloader and compiler report 2.4.10. Gradle's embedded Kotlin 2.2.21 is a separate runtime. No toolchain version change was made because both Android builds passed. Future Flutter minimums and AGP/Kotlin deprecation notices remain maintenance warnings.

The candidate APK is production-signed, non-debuggable, version 1.2.0/code 3, min SDK 24, target/compile SDK 36, and supports `arm64-v8a`, `armeabi-v7a`, and `x86_64`. No install, upgrade, uninstall, data clear, pairing change, or capture modification was performed on the connected Android 16 device. Native Android upgrade and feature acceptance remain pending.

## Portable startup investigation — November 21, 2026

Baseline: Windows 11 Home x64, build 26200, `main` at `4b486a5eaf2ef83a304860d7c464220a97aba004`, aligned with `origin/main`. Real-time antivirus protection remained enabled. C: and E: are local NTFS volumes. All runs used fresh disposable package extractions, test profiles through process-scoped `LOCALAPPDATA`/`APPDATA`, and dedicated temporary directories. “First” means first launch after extraction; OS file caches were not forcibly cleared. Timing is executable process launch to the visible `BookLedger · Book collection manager` window title. Each measured app accepted normal close and its process tree exited normally.

| Package and location | Root process created (+08:00) | Window time |
| --- | --- | ---: |
| v1.2.0-rc1 Portable, executable/temp on E: | 13:49:51.214 first | 2.257 s |
| v1.2.0-rc1 Portable, executable/temp on E: | 13:50:10.764 warm | 2.214 s |
| v1.2.0-rc1 Portable, executable/temp on E: | 13:53:55.309 diagnostic | 3.617 s |
| v1.2.0-rc1 Portable, executable/temp on C: | 13:52:33.696 first | 2.996 s |
| v1.2.0-rc1 Portable, executable/temp on C: | 13:52:39.413 warm | 2.657 s |
| v1.2.0-rc1 Portable, executable/temp on C: | 13:53:49.599 diagnostic | 2.597 s |
| v1.2.0-rc1 Fallback, extracted on E: | 13:50:31.899 first | 1.317 s |
| v1.2.0-rc1 Fallback, extracted on E: | 13:50:35.406 warm | 1.094 s |
| Published v1.1.0 Portable, extracted on E: | 13:50:52.351 first | 1.975 s |
| Published v1.1.0 Portable, extracted on E: | 13:50:57.305 warm | 2.429 s |

Exact hashes: rc1 Portable `b1b06ace51b1c0cc849279c00255528b7796b6a85659a3bea425c52a24138645`; rc1 Fallback `5011a8366c2619d61f4843867e5c32ebb955547045e3103fa9472eba9413e629`; downloaded [published v1.1.0 Portable](https://github.com/hectordoesgorug/BookLedger/releases/download/v1.1.0/BookLedger-v1.1.0-Windows-x64-Portable.zip) `6ae46145f019c6b3bc7638e5cc97c78a9caeee6138e88124af6b5be5ba1bf276` (60,133,742 bytes). The rc1 Portable executable is 25,480,919 bytes. Diagnostic runs recorded a one-file child process starting 1.008 seconds after its parent on E: and 1.293 seconds after it on C:. While the application window was open, its `_MEI` extraction contained 1,038 files totaling 47,078,088 bytes. Its process used about 0.9–1.2 CPU seconds before the window appeared.

**Classification: Environmental limitation (process-selection error in the measurement harness).** The >120-second delay was not reproduced with process-tree-aware timing. The invalid initial probe watched only the windowless PyInstaller parent while its child had the visible dashboard. This explains the long wait in that probe; the earlier >120-second observation is consistent with the same error, but its original instrument was unavailable, so its exact provenance cannot be confirmed. Normal one-file extraction adds about one second relative to the Fallback package in these runs. No Defender event trace or disk performance trace was collected, and these measurements are from one computer rather than a controlled multi-system benchmark.

## Native update discovery and desktop repository link — November 20, 2026

Baseline: `main` at `255d59ed4cd002da2d928c5f91d659003fe5c40b`, aligned with local `origin/main`, with the existing 25-file uncommitted implementation/stabilization changes preserved. The results here are independently observed native checks and subsequent regressions. Earlier automated and reported physical evidence remains below with its original counts and limitations.

### Native Windows checks

The current source ran with the project's `.venv` Python/Tk/ttkbootstrap environment and the normal `BookLedgerApp` implementation. A disposable `AppPaths` root, process-local application-profile paths and library lock isolated the empty test database, configuration and credentials. Test mobile services used disposable storage and ephemeral ports. No existing library was opened. Read-only Tk timer diagnostics supplemented visible native interaction; they did not replace the GUI checks.

| Check | Observed result |
| --- | --- |
| Initial Dashboard at `1280×800` and `1000×650` | **Defect found:** workspace content consumed the available pack height, leaving the status/update labels unmapped at `1×1`. The earlier empty-workspace test missed this case |
| Corrected minimum-size layout | **Passed:** the bottom row is packed before the expanding workspace. Status text and the underlined Check for Updates link remain visible beside one another; long-status/tall-content coverage now verifies mapped controls |
| Light/dark appearance | **Passed:** native Clam light presentation and the application's Dark theme show readable hyperlink colors and hover/focus emphasis. Both Visit GitHub below About and the workspace update link fit at `1000×650` |
| Mouse and keyboard update activation | **Passed:** mouse click and Shift-Tab/Enter open the modeless dialog. Focus diagnostics matched the update link after keyboard navigation |
| Live release discovery | **Passed:** installed/available `1.1.0`, official v1.1.0 notes, and the explicit message “No newer stable version is available.” The source build correctly retains **Unsupported Update** eligibility; it is not represented as a verified frozen package |
| Dialog/readability/normal operation | **Passed:** version text, scrollable plain-text notes and actions are readable in both themes. Closing returns to the main window; search focus and Catalog navigation work normally |
| Network failure | **Passed:** a process-only local HTTPS proxy deliberately held/refused the official GitHub CONNECT request. Checking and disabled retry painted while the request was outstanding, followed by **Unable to Check**, installed `1.1.0`, available `unknown`, and a clear connection/retry message. Closing restored normal navigation. This was a controlled failed request, not a machine-wide network disconnection |
| Visit GitHub | **Passed:** the new text link appears directly below About and shares `TextLink` mouse/keyboard behavior. Ctrl-F then Shift-Tab focused it; Enter opened the official BookLedger repository in the default Brave browser. Browser success, false return and exception paths are also automated |

The status-row regression first failed with the update link unmapped and passed after the pack-order correction. Adding the repository link exposed insufficient sidebar space with a shop logo: a focused run recorded **116 passed, 2 skipped, 1 failed** at the existing footer ordering assertion. Reducing sidebar button vertical padding from four to two pixels per edge retained the new link and the footer. The final minimum-window regression uses the supported maximum `176×66` logo, verifies link placement below About/above the logo, and preserves connection/version containment assertions. No assertion was weakened.

### Native Android checks

Device: **POCO X6 5G / 23122PCD1G**, Android **16 / API 36**. The existing non-debug `com.bookledger.mobile` installation was version **1.1.0 / code 2**. Its signer SHA-256 was **`539e4a74e133604ec420c1d3a19584200e2a926f19f0ba7b4652de0bb7a85f3d`**, differing from the debug signer's **`63f34630bba63eb86397a24eb56bfd022e8a5c17aff84dfa5de97eed1c952378`**. The ordinary debug APK was therefore not installed over it.

A temporary Gradle init script outside the repository changed only the acceptance build's application ID to `com.bookledger.mobile.acceptance` and label to **BookLedger Acceptance**; production Gradle identity/signing configuration stayed unchanged. Manifest/debug-signature checks preceded installation. Native tests used the actual Settings and update implementations, a real isolated pairing service and a synthetic app-private cached JPEG. A temporary debug entry point routed only GitHub API requests to a closed loopback proxy when a marker in that acceptance app's private files existed. Removing that marker restored direct live HTTPS requests. This fault injection did not alter phone Wi-Fi or production app networking.

| Check | Observed result |
| --- | --- |
| Settings structure and placement | **Passed:** pairing, appearance, Clear Data and update controls remain on one page. The teal text update action follows the red Clear Data button with distinct spacing. All controls fit the tested phone viewport. Smaller-viewport/large-text scrolling is covered separately by the automated Settings tests; native forced-small-viewport scrolling was not performed |
| Light and dark presentation | **Passed:** the appearance switch changed the acceptance app in both directions; Settings, version text, release notes and dialog actions remain readable |
| Stable release recognition | **Passed:** installed `1.1.0 (code 2)`, available `1.1.0`, real release notes and the explicit no-newer-version message. **Unsupported Update** remains correct for the debug application |
| Failed request and recovery | **Passed:** the acceptance-only proxy fault showed **Unable to Check**, available `unknown` and a recoverable connection/service message. Back returned to Settings; removing the marker and checking again retrieved v1.1.0 successfully. No installer was invoked |
| Back and repeated checks | **Passed:** Back dismissed the dialogs and returned through Settings to Home. Repeated live checks worked, and pairing still showed an authenticated connection to the isolated desktop service |
| Pairing/preferences/cached image | **Passed within the fixture scope:** four of five compared file hashes were unchanged, including the 631-byte cached JPEG and ordinary preferences. The JPEG SHA-256 remained **`8579c1034f2eddd87ed11c521b7ac944c86802a1f5f3d8b9fc3b28cdb1d71520`**. `FlutterSecureStorage.xml` ciphertext changed while the existing connection controller persisted a validated endpoint during reconnection. Authenticated connectivity remained valid; exact plaintext-token equality was not inspected. No Forget Pairing or Clear Data operation was performed |

The JPEG was a seeded file fixture, not a physical camera capture or active in-memory Bulk queue. Native queue preservation across process termination or an upgrade is not established by these checks. The temporary acceptance package was removed after testing; only the original production package remained. Its version, non-debug flags and **November 18, 2026, 07:51:55** installation-update timestamp were unchanged. The isolated desktop, pairing server and failure proxy were closed. No production app storage, signing material, library data or published assets were changed.

### Regressions after native corrections

| Command | Actual result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_update_archive.py tests/test_app_callbacks.py -q -rs` | **119 passed, 0 failed, 0 skipped**, 7.46 s |
| `.venv\Scripts\python.exe -m pytest tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size -q -rs` | **1 passed, 0 failed, 0 skipped**, 1.95 s, with the maximum-height logo fixture |
| `.venv\Scripts\python.exe -m pytest -q -rs` | **652 passed, 19 skipped, 0 failed**, 109.49 s. Seventeen provider-diagnostic skips cite missing `ttk/sizegrip.tcl`; two callback-geometry cases cite Tcl/Tk initialization files (`ttk/notebook.tcl`, `auto.tcl`). The updated minimum-size case skipped here but passed in the focused command above. Historical mobile-connection intermittency did not recur and is not claimed resolved |
| `.venv\Scripts\python.exe -m compileall -q src tests` and `git diff --check` | **Passed** |
| From `mobile/`, `flutter test test/update_service_test.dart test/update_check_action_test.dart test/mobile_app_settings_test.dart --reporter expanded` | **36 passed, 0 failed, 0 skipped** |
| From `mobile/`, `flutter test --reporter expanded` | **156 passed, 0 failed, 0 skipped** |
| From `mobile/`, `flutter analyze` | **21 informational Material import deprecations, 0 warnings/errors**, exit **1**; the previously classified 19 baseline / 2 new imports remain unchanged |
| From `mobile/`, `dart format --output=none --set-exit-if-changed lib test` | **39 files, 0 changed**, exit 0 |
| From `mobile/`, `flutter build apk --debug` | **Passed**, 39.9 s, using the normal application ID and entry point, without acceptance overrides. Future Gradle/AGP/Kotlin minimum warnings remain |

Normal debug output is `mobile/build/app/outputs/flutter-apk/app-debug.apk`, **180,865,755 bytes**, SHA-256 **`50d8cb2657ebf581791f0a6278de56e404fd1d977f105b2ede5db2c20ce687d3`**. Build Tools badging confirms **BookLedger Companion**, `com.bookledger.mobile`, version **1.1.0 / code 2**, debuggable. It was not installed on the production package. The retained acceptance APK is a separate local test artifact, **204,004,377 bytes**, SHA-256 **`1dbaeebed9e0874003e452527918013cfc9c9d702a1a400b38e76bc9eb53d180`**; its fault-injection entry point is not part of normal builds or tracked source.

Source changes from native acceptance are confined to the status/sidebar layout and repository callback in `src/bookledger/app.py`, the shared `TextLink` in `src/bookledger/ui/updates.py`, explicit development-build version messages in the Python/Dart update services, and their focused regressions in `tests/test_app_callbacks.py`, `tests/test_updates.py` and `mobile/test/update_service_test.dart`. README, progress and update-system documentation reflect the resulting behavior. Test harnesses, fixture secrets and native screenshots remain outside tracked source; incidental generated plugin-order changes were removed.

The source/debug discovery interface has native acceptance evidence on these two environments. Frozen Windows execution, production-signed Android upgrades, physical pending-queue preservation during an upgrade and real installation remain unverified. Final Git remains `main` at the same HEAD with the existing implementation plus these targeted corrections unstaged. No commit, push, issue modification, tag or release publication was performed.

## Update discovery verification stabilization — November 20, 2026

Baseline: `main` at `255d59ed4cd002da2d928c5f91d659003fe5c40b`, aligned with local `origin/main`, with the existing 22-file uncommitted update-discovery change preserved. The earlier results below are historical; this entry records independently reproduced failures and the corrected verification baseline. Update discovery, installation scope, credentials, portable data and published release packages are unchanged.

### Findings and targeted corrections

- **Desktop geometry:** the original isolated test failed at the extra `850 < 850` assumption. A disposable Tk probe measured a valid default `1120×850` window with body/viewport heights `822/822`; at the actual minimum `960×700`, those heights were `822/672`, and scrolling reached `(0.18248175182481752, 1.0)`. Equal body/viewport heights are normal at the content-sized default window. The previous test requested a resize without asserting that Windows had applied it; a single `update()` is not a window-manager acknowledgement. The test now waits for the requested Configure event with a two-second failure timeout, asserts exact dimensions, derives the default from content height and exercises larger sizes relative to that default. It retains body-overflow, positive scroll-offset, action reachability, field alignment and preview-growth assertions at `960×700`. No production form layout change was needed. The historical `798/798` observation was not independently reproduced before correction in this isolated run; it is consistent with measuring the old viewport and is no longer accepted without checking the actual window size.
- **Camera fixture:** the old focused regression independently reproduced Windows errno 32 during deletion of its own temporary directory. It supplied ten non-image bytes to `Image.file`, used a fixed 100 ms sleep for capture, and did not explicitly dispose the retaken camera or finish/evict image work before fixture deletion. The fixture now supplies a valid 2×3 PNG, pumps until capture readiness and decoded `RawImage` availability while yielding to real IO, then unmounts, settles and evicts that exact file image before cleanup. The original byte-preservation checks remain; a new assertion verifies both camera controllers were disposed. The condition waits fail after five seconds; no fixed delay, delete retry, forced deletion or exception suppression was added. No production camera leak was established.
- **Banner fixture:** the old test independently reproduced expected ratio `3.0` versus `Infinity`. `pumpAndSettle()` can finish without pending frames while native asset IO/decoding remains unfinished; the image then has zero height. The test now loads and precaches the real asset outside FakeAsync before displaying the home screen, fails on decode errors/timeouts, and retains the original rendered ratio assertion. Production banner rendering was not changed. Exploratory attempts that awaited already-pending fake-zone image futures stalled and were interrupted; one intermediate combined run recorded 1 passed / 1 failed with synchronization timeouts before the final condition-based repair. These attempts are not counted as successful verification.
- **Android build:** only the AGP pin changed, **9.1.0 → 9.1.1**, in `mobile/android/settings.gradle.kts`. [AGP's compatibility table](https://developer.android.com/build/releases/agp-9-1-0-release-notes) supports the existing Gradle 9.3.1 wrapper. Inspected toolchain: Flutter **3.50.0**, Dart **3.14.0**, Android SDK Build Tools **36.0.0**, Android Studio JBR **25.0.4**, Java/JVM target **17**. The Kotlin plugin declaration remains **2.4.0**; Flutter reports effective Kotlin **2.4.10** during the build, while Gradle's own embedded Kotlin is **2.2.21**. No wrapper, Kotlin, Java, signing, package identity or version change was made. Dependency validation remains enabled. Flutter warns of future minimums Gradle 9.5.0, AGP 9.3.1 and Kotlin 2.4.20; the direct Gradle check also emits JDK native-access warnings. These are maintenance warnings, not the former build-stopping AGP minimum error.
- **Analysis:** all **21** findings are `deprecated_member_use` infos for `package:flutter/material.dart`, whose installed SDK entry point is marked deprecated after 3.47.0-0.0.pre. A comparison with HEAD finds **19** baseline imports and **2** new imports (`updates/update_check_action.dart` and its test). The new imports add the same SDK migration diagnostic, not a correctness warning. `material_ui` is not a current project dependency; a partial migration or private SDK imports would add scope and compatibility risk. The existing public import convention is retained, without local or global suppression. There are no analyzer warnings/errors or new control-flow findings. Analysis still exits 1 and is an explicitly evaluated exception, not a clean pass.

Changed during stabilization: `tests/test_intake_ui.py` (geometry synchronization), `mobile/test/photo_camera_controls_test.dart` (valid image/lifecycle regression), `mobile/test/widget_test.dart` (banner IO/decode synchronization), `mobile/android/settings.gradle.kts` (AGP patch), `mobile/README.md` (build baseline), `docs/UPDATE_SYSTEM.md`, `PROGRESS.md` and this report (verification and acceptance limits). Existing update-discovery files/tests were preserved. Incidental generated Windows plugin-order changes were removed.

### Final verification commands

Desktop commands run from the repository root; Flutter/Dart commands run from `mobile/`:

| Command | Result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable -q -rs` | Before correction: 1 failed (`850 < 850`); after correction: **1 passed, 0 failed, 0 skipped**, 3.86 s |
| `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_update_archive.py tests/test_intake_ui.py tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size -q -rs` | **77 passed, 1 skipped, 0 failed**, 21.61 s; dialog test skipped for `tcl_findLibrary` initialization failure |
| `.venv\Scripts\python.exe -m pytest -q -rs` | **650 passed, 18 skipped, 0 failed**, 61.41 s; geometry regression passes. Seventeen provider-diagnostic cases skip for missing `ttk/sizegrip.tcl`; the sidebar geometry case skips for missing `ttk/defaults.tcl`. No assertion was suppressed |
| `.venv\Scripts\python.exe -m compileall -q src tests` | **Passed**, exit 0 |
| `git diff --check` | **Passed**, exit 0; configured LF-to-CRLF notices only |
| `flutter test test/update_service_test.dart test/update_check_action_test.dart test/mobile_app_settings_test.dart --reporter expanded` | **36 passed, 0 failed, 0 skipped** |
| `flutter test test/photo_camera_controls_test.dart test/widget_test.dart --name 'retake restores guide mode and captured bytes unchanged\|home banner asset loads and keeps its source aspect ratio' --reporter expanded` | Before correction: **0 passed, 2 failed, 0 skipped**, independently reproducing both Flutter failures |
| `flutter test test/photo_camera_controls_test.dart test/widget_test.dart --name 'retake restores guide mode and captured bytes unchanged\|home banner asset loads and keeps its source aspect ratio\|Settings sections fit a typical portrait screen in order\|Settings scrolls on small screens with enlarged text' --reporter expanded --timeout 30s` | **Three consecutive runs: 4 passed, 0 failed, 0 skipped each** |
| `flutter test --reporter expanded` | **156 passed, 0 failed, 0 skipped** |
| `flutter analyze` | **21 infos, 0 warnings, 0 errors**, exit **1**; evaluated SDK-deprecation exception described above |
| `dart format --output=none --set-exit-if-changed lib test` | **39 files, 0 changed**, exit 0 |
| `flutter build apk --debug` | **Passed**, 303.8 s; native Android/Kotlin compilation completed, no device installation |
| In `mobile/android/`, process-local `JAVA_HOME` set to Android Studio's JBR, then `.\gradlew.bat --version` and `.\gradlew.bat :app:buildEnvironment --console=plain` | **Passed**; Gradle 9.3.1 / Java 25.0.4 verified, build-environment task successful |

An initial test-selection command used `--plain-name` with a regex alternation and selected no tests; it exited 1 and was corrected to `--name`. This was a command-selection error, not a regression result. Initial synchronization probes were limited to disposable fixtures; no real captures or library data were used.

Debug output: `mobile/build/app/outputs/flutter-apk/app-debug.apk`, **180,865,703 bytes**, SHA-256 **`c1a636e5cf9e98a08553f95272c5cf259b1957c5c9d9be0d1ded475ce4068f36`**. Android Build Tools `aapt dump badging` confirms `com.bookledger.mobile`, version name **1.1.0**, version code **2**, launchable `com.bookledger.mobile.MainActivity` and `application-debuggable`. This is a local debug artifact, not a published release or proof of production signer continuity.

The automated baseline is suitable for code review and native acceptance with the explicitly classified Tcl/Tk skips and SDK deprecations. It does not establish complete native visual/theme/accessibility acceptance, frozen Windows runtime behavior or production-signed Android upgrade/data preservation. Historical intermittent mobile-connection failures did not recur in this full desktop run; their root cause remains unproven. Real installation is still unimplemented. Final Git remains on the same HEAD with all implementation/stabilization changes unstaged, no staged changes and no commits, pushes, issue changes, releases or device installation.

## Explicit update discovery — November 20, 2026

Baseline: clean `main` at `255d59ed4cd002da2d928c5f91d659003fe5c40b`, matching the local `origin/main` reference. Desktop and Android now have explicit stable-release discovery, platform-asset validation, version/notes dialogs and unsupported-development-build handling. The desktop action is a keyboard-accessible status-row hyperlink; Android's action is directly below Clear Data. No startup check, download, installer, application-file replacement, version bump or production-data change was performed. [The update system design](docs/UPDATE_SYSTEM.md) documents installation proposals and a read-only ZIP inspection prototype.

### Changed files

| Files | Purpose |
| --- | --- |
| `src/bookledger/services/updates.py`, `src/bookledger/ui/updates.py`, `src/bookledger/app.py` | Stable release discovery, desktop hyperlink and nonblocking dialog |
| `src/bookledger/services/update_archive.py` | Read-only checksum/path/layout prototype |
| `mobile/lib/updates/update_service.dart`, `mobile/lib/updates/update_check_action.dart`, `mobile/lib/settings/mobile_app_settings.dart`, `mobile/lib/settings/settings_screen.dart`, `mobile/android/app/src/main/kotlin/com/bookledger/mobile/MainActivity.kt` | Android discovery/dialog/placement, installed-build metadata and allowlisted release-page opening |
| `tests/test_updates.py`, `tests/test_update_archive.py`, `tests/test_app_callbacks.py` | Desktop service, UI, archive and minimum-shell regressions |
| `mobile/test/update_service_test.dart`, `mobile/test/update_check_action_test.dart`, `mobile/test/widget_test.dart` | Android service/UI/data-preservation fixtures and Settings placement |
| `README.md`, `mobile/README.md`, `docs/ARCHITECTURE.md`, `docs/PRIVACY_NOTICE.md`, `docs/UPDATE_SYSTEM.md`, `PROGRESS.md`, `TEST_REPORT.md` | Current-source behavior, network disclosure, installation proposal and verification limits |

### Automated checks

- `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_update_archive.py -q -rs`: **47 passed, 0 skipped, 0 failed** after the ZIP fixture correction. The final focused command added `tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size`: **47 passed, 1 skipped, 0 failed** in 1.97 seconds. A new dialog test skipped because Tcl/Tk initialization could not load `icons.tcl`; the minimum-window shell test passed, including link containment and non-overlap with a long status. A broader focused run including all `tests/test_app_callbacks.py` had **114 passed, 2 skipped, 0 failed** in 3.88 seconds. Tcl/Tk initialization is inconsistent across runs; a passing run does not resolve the missing-library environment.
- `.venv\Scripts\python.exe -m pytest -q -rs`: final run **648 passed, 19 skipped, 1 failed** in 62.20 seconds. `test_form_minimum_size_keeps_scrollable_content_reachable` still fails at `798 > 798`. Skips cite incomplete Tcl/Tk libraries or display initialization. Earlier full runs were **634 passed, 19 skipped, 1 failed** in 65.60 seconds before the archive tests (the same form assertion), and **649 passed, 18 skipped, 1 failed** in 48.94 seconds after prototype integration (the fake shell root lacked the new update callback). That harness regression was fixed by supplying the callback stub; the final shell test passes. The form assertion was not changed. Mobile-connection assertions passed in the final run; historical intermittent failures remain unresolved.
- From `mobile/`, `flutter test test/update_service_test.dart test/update_check_action_test.dart --reporter expanded`: **30 passed, 0 skipped, 0 failed**. The final full suite also passes all update tests, including numeric/prerelease ordering beyond native integer range. Tests cover stable-only flags/tags, no downgrades, missing/duplicate/untrusted assets, malformed responses, network/rate-limit/timeout failures, no startup request, UI busy/error/retry/disposal and read-only preference/capture behavior. The Settings placement assertions pass in the full suite. Mocked services/platform channels establish behavior under those fixtures, not Android installation or signer compatibility.
- From `mobile/`, `flutter test --reporter expanded`: final **155 passed, 0 skipped, 1 failed**. `retake restores guide mode and captured bytes unchanged` fails during existing fixture teardown at `test/photo_camera_controls_test.dart:169`: Windows `PathAccessException`, errno 32, deleting a temporary directory with an open file. The earlier full run had **154 passed, 0 skipped, 2 failed**; it also failed `home banner asset loads and keeps its source aspect ratio` with expected ratio `3.0` versus `Infinity` from zero height. Both failures reproduced in isolated reruns; the banner test passed in the final full run and remains intermittent. Camera/home production code and these assertions were not changed; no root-cause fix is claimed.
- From `mobile/`, `flutter analyze`: exits **1**, with **21 informational Material import deprecations**, no warnings or errors under Flutter 3.50.0 / Dart 3.14.0. Nineteen are in existing files and two in the new UI/test imports, which follow the repository's Material convention. New control-flow lint findings were corrected. Migrating the whole application to the SDK's replacement Material package is outside this change.
- From `mobile/`, `dart format --output=none --set-exit-if-changed lib test`: final **39 files, 0 changed**, exit **0**, after formatting the new regression assertions.
- From `mobile/`, `flutter build apk --debug`: **failed before native source compilation**. Installed Flutter requires Android Gradle Plugin **9.1.1 or newer**; the repository pins **9.1.0**. It also warns that Gradle **9.3.1** should move to **9.5**. Build dependencies and validation were not bypassed or changed. Native Kotlin compilation, a current APK and physical Android UI/upgrade acceptance remain unverified.
- `.venv\Scripts\python.exe -m compileall -q src tests` and `git diff --check`: **passed**. Git emits configured LF-to-CRLF notices only.

Synthetic archive tests verify SHA-256 matching, portable/fallback structure, traversal/absolute/Windows ambiguous paths, protected files, duplicate paths, symlinks and size limits without extraction. Disposable sentinels and mocked platform calls check that discovery does not write library/configuration/capture files or call preference/clear/pairing operations. These checks do not prove safe staging, helper activation, rollback, Windows lock handoff or Android installation.

### Live discovery and remaining acceptance

Read-only GitHub release metadata was inspected on November 20, 2026. Both implemented clients contacted the official endpoint and returned installed/available `1.1.0`, **4,542 characters** of notes and **Unsupported Update** in their actual development context. The stable v1.1.0 release advertises both expected Windows ZIPs, the Android APK and `SHA256SUMS.txt`. Release archives/APKs were not downloaded or installed; no newer live release exists in this check, so Update Available is demonstrated with deterministic fixtures.

Native visual/theme/accessibility acceptance, frozen one-file/fallback discovery and production-signed Android checks remain pending. The helper/installer design explicitly gates file ownership, signing trust, update protocol versions, clean shutdown/locks, rollback and schema migration. Real updating remains unimplemented. Issue #22 is not complete, and no issue, commit, push, tag, release or published artifact was changed. Final source changes remain unstaged on the same `main` HEAD; unrelated generated plugin-order changes were removed.

## Provider defaults and candidate feasibility — November 20, 2026

Baseline: clean `main` at `5fe714fc36e6fee2c4ddc4301da1b608e98b754c`, matching the local `origin/main` reference. Hardcover is now enabled before Booktopia in fresh/default configurations. Bigbook remains disabled and available for manual activation. Explicit saved ordering and enabled states are preserved. The existing missing-token guard makes no network request and permits later-provider fallback; the regression checks its authentication diagnostic and Booktopia completion. Provider authentication, schemas and persistence were not redesigned.

- `.venv\Scripts\python.exe -m pytest tests/test_provider_settings.py tests/test_archive_org.py tests/test_booktopia.py tests/test_metadata.py tests/test_hardcover.py tests/test_provider_diagnostic.py tests/test_intake_ui.py -q -rs`: **223 passed, 17 skipped, 0 failed** in 15.25 seconds. Skips cite missing Tcl/Tk files or unavailable initialization. Coverage includes fresh defaults, configurations without provider preferences, preserved customized settings/configuration bytes, missing-token no-network behavior, chain fallback, aggregation, diagnostics and default provider status rows.
- `.venv\Scripts\python.exe -m pytest -q -rs`: **601 passed, 19 skipped, 1 failed** in 54.25 seconds. `test_form_minimum_size_keeps_scrollable_content_reachable` again failed because body and viewport heights were both 798, making `798 > 798` false. The mobile connection assertions passed in this run; their earlier intermittent failures remain unresolved. Tcl/Tk failures account for the skips. No assertion was weakened or failure suppressed, and this run does not establish that intermittent failures are fixed.
- `.venv\Scripts\python.exe -m compileall -q src tests` and `git diff --check`: **passed**. Git emitted configured LF-to-CRLF notices only.
- Official ISBNdb, Goodreads and OCLC documentation was reviewed for [candidate feasibility](docs/METADATA_PROVIDER_FEASIBILITY.md). No candidate catalog API requests, subscriptions, trial activations, purchases or new credentials were used. Public documentation and OpenAPI access do not establish live metadata coverage or latency. ISBNdb's browser-readable terms impose retention/deletion conditions; Goodreads has no established obtainable public developer route; OCLC eligibility and reuse restrictions block a general independent-user catalog integration.

Issue #2 was inspected and remains open for review and disposition of all three candidates. No issue-description change, completion comment or closure was performed. Native Windows acceptance of the defaults/diagnostic presentation was not performed; automated checks and prior live provider samples have narrower scope.

## Metadata provider compatibility — November 20, 2026

Baseline: clean `main` at `780798f3442dc3ea3008c9a93cc3ebc305006156`, matching the local `origin/main` reference. Existing description shortening is integrated. This reassessment used public bibliographic identifiers, existing local credentials loaded through `AppConfigStore`, and read-only HTTPS requests. No library database, inventory, backups, provider order, enablement, or credentials were changed. The root configuration bytes were checked before and after the bounded sample run and were unchanged; the profile fallback was absent. Credential values and raw exception bodies are excluded from this report.

### Contract findings

The [official Hardcover documentation repository](https://github.com/hardcoverapp/hardcover-docs/tree/d9439f56e9eccca6d4589fb6897068b12bc3d045) was inspected at `d9439f56e9eccca6d4589fb6897068b12bc3d045`. Its [GraphQL schema](https://github.com/hardcoverapp/hardcover-docs/blob/d9439f56e9eccca6d4589fb6897068b12bc3d045/schema.graphql) and successful authenticated live introspection show that `books.author_names`, `books.genres`, and `editions.description` are absent. Older rendered schema pages still list those fields, so they were not used as the current contract.

The query now requests edition/book contributions with author names, book description, and `book.cached_tags`. Only explicit `Author` contributions populate Author, preferring edition credits and falling back to work credits. Only the `Genre` category supplies Genre; mood and general tags do not. Genre still must satisfy the catalog's approved list. Edition title takes precedence over work title. Publisher, release fields, edition information/format, and pages use supported fields; missing fields remain optional. Both ISBN forms are queried, and unrelated returned identifiers remain rejected.

The [current getting-started source](https://github.com/hardcoverapp/hardcover-docs/blob/d9439f56e9eccca6d4589fb6897068b12bc3d045/src/content/docs/api/Getting-Started.mdx) describes PAT permissions and user-selected expiration introduced after the legacy token system. Its capability map lists catalog read scopes for editions, books, contributions, authors, and publishers; no write scope is needed by this adapter. Actual least-privilege-token enforcement was not live-tested. Legacy tokens can have access equivalent to `all`; the former fixed January 1 expiry description should not be applied to every current PAT. Bearer authentication succeeded; the separate bare-token probe returned HTTP 400. Saved credentials may contain either a bare token or a Bearer prefix; requests now send exactly one prefix. HTTP and GraphQL failures retain sanitized classifications. The current free plan documents 5,000 daily requests, 60 per minute, and burst capacity 10. Each top-level alias counts toward quota; the two ISBN selections cost two units per lookup. Live rate headers agreed with those limits. The old rendered maximum-depth statement was not assumed to apply: the corrected query with nested contributions was accepted live.

[Hardcover's OAuth guidance](https://github.com/hardcoverapp/hardcover-docs/blob/d9439f56e9eccca6d4589fb6897068b12bc3d045/src/content/docs/api/OAuth.mdx) recommends OAuth for applications used by others. PAT entry remains suitable for a personal tool but is not the recommended long-term distributed-app sign-in design. A separately scoped OAuth/PKCE implementation and appropriate token storage should be assessed before promoting Hardcover as a default provider. No OAuth implementation or credential migration was performed. Only public catalog metadata was requested; no user-library or account mutations were attempted.

[BigBook's official documentation](https://bigbookapi.com/docs/) confirms `GET /search-books?isbn=...`, nested `books` groups, `GET /{id}`, and `x-api-key` authentication. Live responses agreed. The detail sample supplies title, authors, description, numeric publication year and page count. Publisher, edition, genre, and SRP are not inferred. The documented/live sample puts ISBN-10 `0439139597` in both ISBN fields; ISBN equivalence still verifies it for `9780439139595`. This is not evidence that other editions can be accepted without matching identifiers. Missing or malformed `books` arrays now produce an invalid-response failure rather than a confirmed miss. Transport errors from both adapters are sanitized, including exception messages that contain credentials.

BigBook documents daily quotas, free-plan throughput of 60 requests per minute, HTTP 402 for exhausted daily allocation, and HTTP 429 for rate limiting. Quota headers were observed on every successful sample response. The tested account began with 50 daily units and ended with 41; this is an observed account allocation, not a promise about every plan. Search and detail calls continue to share one five-second provider budget. No live retries or automatic backoff were used.

### Bounded live requests

Hardcover: ten POST requests total to `https://api.hardcover.app/v1/graphql`. No tokens were included in the URL or GraphQL variables.

| Request | Selection/input | Observed outcome | Total duration |
| --- | --- | --- | --- |
| 1 | Introspection of edition, book, and contribution field names | Bearer accepted; HTTP 200, no GraphQL errors | 0.964 s |
| 2 | Original adapter, `9780547928227` | Lookup failed, provider classification; HTTP status was not captured for this baseline call | 0.793 s |
| 3 | Corrected contract probe, `9780547928227`, one edition plus public credits/tags | HTTP 200; verified ISBN and supported fields | 0.825 s |
| 4 | Bare-token comparison, edition ID 0 with limit 1 | HTTP 400; no account records requested | 0.835 s |
| 5 | Repaired adapter, fiction `9780547928227` | HTTP 200; title, author, ISBN, genre, publisher, year, edition, pages, description | 1.105 s |
| 6 | Repaired adapter, nonfiction `9780062316097` | HTTP 200; same nine fields | 1.026 s |
| 7 | Repaired adapter, academic `9780306406157` | HTTP 200; same fields except genre | 0.873 s |
| 8 | Repaired adapter, equivalent ISBN-10 `054792822X` | HTTP 200; same nine fields as fiction ISBN-13 | 1.056 s |
| 9 | Repaired adapter, synthetic `9780000000002` | HTTP 200; unexpectedly matched a sparse record: title, author, ISBN, genre, year | 0.833 s |
| 10 | Synthetic `9799999999990`, direct edition ISBN-13 selection | HTTP 200; empty edition list, no GraphQL errors | 0.790 s |

Requests 5–9 used the adapter's `byIsbn13` and `byIsbn10` selections with the entered ISBN and its valid equivalent. Every retrieved adapter result passed identifier verification. The synthetic ISBN in request 9 is not a reliable no-result fixture: the service actually contains a record for it. Request 10 establishes an empty live result; it does not establish that every synthetic identifier will be absent.

BigBook: nine GET requests total to `https://api.bigbookapi.com`, all with `x-api-key` authentication and no key in the URL.

| Request | Path/input | Observed outcome | Total duration |
| --- | --- | --- | --- |
| 1 | `/search-books?isbn=9780547928227` | HTTP 200, empty books | 1.147 s |
| 2 | `/search-books?isbn=9780062316097` | HTTP 200, empty books | 0.593 s |
| 3 | `/search-books?isbn=9780306406157` | HTTP 200, empty books | 0.578 s |
| 4 | ISBN-10 input `054792822X`, normalized request `/search-books?isbn=9780547928227` | HTTP 200, empty books | 0.240 s |
| 5 | `/search-books?isbn=9780000000002` | HTTP 200, empty books | 0.641 s |
| 6 | `/16384516`, the official documentation example | HTTP 200, title, authors, description, year, pages, equivalent ISBN-10 | 0.680 s |
| 7 | `/search-books?isbn=9780439139595` | HTTP 200, nested group containing ID 16384516 | 0.795 s |
| 8–9 | Complete adapter lookup for `9780439139595`: same search followed by `/16384516` | Both HTTP 200; Retrieved with verified ISBN and six mapped fields | 0.900 s total; response-opening times 0.667/0.232 s |

Empty searches establish limited coverage for these exact identifiers at this time, not a confirmed endpoint defect. The successful documentation example establishes live search/detail compatibility and ISBN equivalence. Live edition mismatch was not deliberately induced; rejection of unrelated editions, credential failures, quota/rate-limit errors, and network failures were tested with deterministic fixtures. No invalid credentials were sent to either live service.

### Recommendations and automated verification

- Hardcover: retain available for manual enabling, disabled by default. The query repair passed bounded live validation. Coverage, scoped-PAT enforcement, future schema changes, and distributed-app authentication still need attention; assess OAuth separately before wider promotion.
- BigBook: retain available for manual enabling, disabled by default. Authentication and one complete ISBN lookup worked, but coverage was sparse in the representative sample and each successful search may require additional quota for details.
- `.venv\Scripts\python.exe -m pytest tests/test_hardcover.py tests/test_bigbook.py tests/test_metadata.py tests/test_provider_settings.py -q`: **80 passed** before the additional regression cases.
- `.venv\Scripts\python.exe -m pytest tests/test_hardcover.py tests/test_bigbook.py tests/test_metadata.py tests/test_provider_settings.py tests/test_provider_diagnostic.py tests/test_intake_ui.py -q -rs`: **167 passed, 17 skipped, 0 failed**. Skips cite incomplete Tcl/Tk files or unavailable display initialization. Automated checks cover both ISBN forms, verified/mismatched editions, explicit author roles, optional fields, malformed responses, HTTP 401/402/403/429/500/503, GraphQL errors over HTTP 200, credential redaction, network/timeout failures, a shrinking five-second detail budget, chain fallback/precedence, diagnostics, manual-value preservation, and default-disabled settings.
- First `.venv\Scripts\python.exe -m pytest -q -rs`: **598 passed, 19 skipped, 1 failed** in 60.96 seconds. The failure was `tests/test_mobile_connection.py::test_pairing_consumes_expiring_credential_and_authenticates_device`: HTTP 200 was received but the immediate `connected` assertion was false. That test passed on an isolated rerun (**1 passed** in 0.51 seconds). The unchanged connection handler writes the response before recording connection confirmation, which permits a timing race with that assertion. This is an explanation supported by the ordering, not a completed mobile fix. The skips cite Tcl/Tk initialization or missing files. The prior minimum-window geometry failure did not recur.
- Confirmation `.venv\Scripts\python.exe -m pytest -q -rs`: **597 passed, 19 skipped, 2 failed** in 57.86 seconds. The minimum-window geometry check recurred (`798 > 798` was false), and `tests/test_mobile_connection.py::test_connection_confirmation_expires_recovers_and_is_cleared_by_unpair` failed an immediate `connected` assertion after HTTP 200. Neither the form geometry nor mobile connection implementation/tests were changed. Provider regressions remained passing; the full suite is not green. These failures remain unresolved and were not suppressed or repaired as part of the provider changes.
- `.venv\Scripts\python.exe -m compileall -q src tests` and `git diff --check`: **passed**. Git emitted configured LF-to-CRLF notices only.

Native Windows acceptance of Settings and diagnostics was not performed. Mocked success and error fixtures do not establish live service availability beyond the requests recorded above.

## Android release-readiness audit - November 17, 2026

Baseline: clean `main` at `b50d2cfb900f593779d693dc11accd7b4d88afaa`, matching `origin/main`. The audit report is `docs/ANDROID_RELEASE_READINESS_AUDIT.md`; this entry records new runs without replacing earlier results.

- `flutter test --reporter expanded`: **126 passed, 0 failed, 0 skipped** across 12 test files. The suite covers ISBN validation and scanning callbacks, manual/no-ISBN capture, photo correction and Retake, Queue insertion and capacity, early completion, mocked transfer/reconnection/retry, camera controls, Settings, Clear Data, and layout.
- `flutter analyze`: **no issues**.
- `dart format --output=none --set-exit-if-changed lib test`: **35 files checked, 0 changed**.
- `flutter build apk --debug`: **succeeded**. Gradle reported a JDK restricted-native-access warning; dependency resolution reported 19 newer package versions incompatible with current constraints. No packages were upgraded.
- `.venv\Scripts\python.exe -m pytest -q`: **516 passed, 19 skipped, 0 failed**. The skips concern Tk/display-dependent tests in this environment; they are not Android test skips.
- `git diff --check`: **passed** on the final documentation diff; Git reported only its configured LF-to-CRLF notice for `THIRD_PARTY_NOTICES.md`.

On a Xiaomi/Poco 23122PCD1G running Android 16 (API 36), the built debug APK was installed as a fresh install after the phone accepted its install prompt; no app data was cleared. Cold first launch (6.29 seconds), warm resume (0.27 seconds), and cold launch after force-stop with Camera permission granted (5.93 seconds) reached a responsive home screen. A second background/foreground resume while the photo camera was active returned to a working preview with Torch off. Bounded logcat searches and visible observation found no BookLedger ANR; the earlier ANR cause remains unknown.

Disposable physical checks passed for initial Scan/Manual/No ISBN choices, No ISBN photo capture without Save, disabled Send while unpaired, photo-preserving Cancel Change and Manual correction, canceled Retake, successful Retake replacement (old app-private photo removed), camera Guide/Zoom persistence across force-stop, and Torch reset after backgrounding. Bulk capacity 5: Queue reached 1/5 and opened the scanner, scanner X retained the queued entry, a hold outside the scanner made Send appear without sending, and a separate five-photo batch progressed to 5/5 with no sixth scanner. Test captures were removed through normal app navigation and app-private cache inspection; the debug APK remains installed. A real barcode scan, capacity 20 physical run, authenticated reconnect, transfer and desktop acknowledgment, production-signed upgrade, and fresh release build were **not performed** in this audit.

## Android Issue #16 - November 17, 2026

Revised intake uses identifier selection, photography, then explicit Send/Queue without Save. Tests cover immediate readiness, correction/Retake preservation, stale camera-session rejection, next-scan progression, capacity/early finish, reconnect and failed-transfer retry, small-screen layout, camera controls and Settings.

Physical Android 16 checks: debug APK installed; initial 2x2 layout inspected; No ISBN opened the camera; test photograph captured; manual ISBN correction retained it; canceled Retake restored it; Bulk Queue advanced to the next scanner (1/5); scanner cancellation retained the queue; hold Queue produced Send for the partial batch. No inventory was transferred. Initial launches displayed Android input-focus ANR dialogs; after dismissal and granting Camera permission the intake screens responded. The startup warning has not been isolated. Full-capacity progression, real barcode detection, permission denial, saved-preference restart, and authenticated reconnect/transfer remain unverified on hardware. The debug APK remains installed for further testing.

Automated results: `flutter test` - 124 passed, 0 failed, 0 skipped. `flutter analyze` - no issues. `dart format --output=none --set-exit-if-changed lib test` - 35 files, 0 changed. `flutter build apk --debug` succeeded; Gradle warned about restricted `System.load` native access, and dependency resolution reported 19 newer incompatible versions (no dependency changes made). `git diff --check` passed. No desktop code changed; desktop tests were not rerun. Camera-failure recovery and readable identifier-choice controls were included in the final APK rebuild; the final APK was installed without uninstalling or clearing app data.

# Test report history

Record started: 2026-10-19; latest dated entry: 2026-11-20.

This is a record of specific test runs, investigations, and reported physical tests, not a current comprehensive validation certificate. Results and limitations apply to the dates and environments recorded in each section. The 2026-11-15 Milestone 5 source-level run did not establish clean-machine Windows compatibility or physical Android end-to-end transfer/cataloging; a separate reported final-asset session on 2026-11-16 is recorded below.

## Optional bibliographic Subtitle support (2026-11-17)

Schema v12 adds nullable `book_records.subtitle`; the sequential v11 migration does not rewrite existing titles or copy/sales rows. Add/Edit accepts and clears Subtitle independently. Catalog search includes Subtitle, Catalog displays `Title: Subtitle` only below 60 characters and otherwise displays main Title, Inventory always combines them, and Book Details separates them. ISBN providers retain their existing full-title/empty-field behavior, posters continue to use main Title, and Android code is unchanged. No-ISBN duplicate detection remains exact main Title plus Author, so legacy rows with subtitle text embedded in Title may not automatically match a newly separated pair.

Migration, persistence, title formatting/threshold, search, Inventory and Details display, provider handling, poster binding, mobile-originated intake, and backup/restore tests were added or updated. Disposable databases and backup archives were used; no actual library records were modified.

- `.venv\Scripts\python.exe -m pytest tests\test_catalog.py tests\test_catalog_card_text.py tests\test_app_callbacks.py tests\test_intake_ui.py tests\test_posters.py tests\test_uuid_backup_restore.py tests\test_mobile_incoming.py -q -rs --basetemp=.pytest-tmp-issue15-focused-recheck` — **208 passed, 2 skipped**. Skips were Tcl/Tk-dependent geometry tests.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-issue15-final-suite` — **516 passed, 18 skipped, 1 failed**. The single failure was `test_connection_confirmation_expires_recovers_and_is_cleared_by_unpair`, which observed `connected == False` after its authenticated request; the same test passed when rerun alone (**1 passed**). A second full-suite run reproduced that one timing-sensitive failure. The Issue #15 focused tests passed.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed. `git diff --check` — passed; Git emitted only configured LF-to-CRLF notices.

Tk tests that skipped could not load local Tcl/Tk files. The failed mobile-connection test does not exercise changed Issue #15 modules; it remains an unresolved full-suite warning rather than being represented as a pass.

The first combined focused run also exposed two form-window size assertions that depended on Tk applying a resize before measurement. They passed when rerun alone; the form test now processes the requested geometry update before asserting, and the final focused run passed.

## Catalog performance investigation (2026-11-17)

Synthetic libraries were created in disposable temporary directories at 20, 100, 500, and 1,000 copies. They used varied titles, authors, genres, statuses, prices, locations, and optional metadata, plus a representative 1,200 × 1,800 JPEG cover. Database query timings are medians of five calls; sort timings are medians of seven calls through 500 rows and one call at 1,000 rows; image timings include opening, RGB conversion, thumbnail resizing, and Sold tinting. The same generated JPEG was reused per row to make the repeated image-processing cost comparable. The image benchmark used three-run medians through 500 rows and one run at 1,000 rows because of runtime. The OS file cache was warm during the repeated image runs; cold disk startup was not isolated, and the application has no thumbnail cache.

| Copies | Full query median | Filtered query median | Sort | Image baseline | Image optimized |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 0.93 ms | 0.86 ms | 0.01 ms | 283.22 ms | 219.31 ms |
| 100 | 1.71 ms | 1.55 ms | 0.03 ms | 1,392.77 ms | 1,110.66 ms |
| 500 | 6.36 ms | 4.59 ms | 0.13 ms | 6,965.84 ms | 5,468.12 ms |
| 1,000 | 11.58 ms | Not measured | 0.42 ms | 13,376.46 ms | 11,182.95 ms |

The dominant measured separable stage was repeated image processing. The app retrieves records once per population and sorts them in memory; no N+1 query path was found. Reusing a loaded RGB image for the resize avoids an extra full-resolution RGB copy while preserving full-resolution sampling. Exact pixel comparisons against the prior processing sequence passed for synthetic RGB JPEG and RGBA PNG covers, including Sold tinting. A faster JPEG draft-resize alternative was rejected after visual inspection showed fine-detail artifacts.

No thumbnail cache, background worker, pagination, or virtualization was added: these add invalidation, memory, or interaction complexity, and the measured full-resolution resize change improves the image stage by about 16–23%. Actual widget construction, complete refresh/navigation timing, scrolling responsiveness, and process memory were not measured. The local Tcl/Tk installation lacks required ttk theme files, so full visual card validation remains unverified.

- `.venv\Scripts\python.exe -m pytest tests\test_catalog.py tests\test_catalog_card_text.py tests\test_app_callbacks.py -q -rs --basetemp=.pytest-tmp-issue11-catalog-final` — **138 passed, 1 skipped**. The skipped Tk geometry test could not load Tcl/Tk files.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-issue11-full` — **507 passed, 18 skipped**. Tk UI tests skipped because the installed Tcl/Tk distribution is missing required files, including ttk theme assets.
- The two added thumbnail pixel-preservation cases are included in the focused and full-suite totals.

## Initial final-asset physical smoke session (reported, 2026-11-16)

This physical session was reported using the exact final Windows ZIP and Android APK after the assets had been verified. The tests were not independently observed. No errors were reported. The Windows device was described as a Windows 11 laptop; device model, Windows build, Android model/OS, and whether Android installation was fresh or an upgrade were not supplied.

| # | Result | Reported scenario |
| ---: | --- | --- |
| 1 | PASS | Windows ZIP size and SHA-256 matched. |
| 2 | PASS | Fresh Windows extraction and launch without Python. |
| 3 | PASS | Desktop version, navigation, Settings, About, and theme selection. |
| 4 | PASS | Disposable book add, edit, search, and photo handling. |
| 5 | PASS | Exact Android APK verified and installed/upgraded; fresh-install versus upgrade was not specified. |
| 6 | PASS | Android version and camera permissions. |
| 7 | PASS | ISBN scanning, manual ISBN entry, and No ISBN. |
| 8 | PASS | Photo capture and preview. |
| 9 | PASS | Single Entry and Bulk Entry workflows. |
| 10 | PASS | QR and manual pairing. |
| 11 | PASS | Single Entry transfer with ISBN and photo. |
| 12 | PASS | Bulk Entry transfer. |
| 13 | PASS | Desktop cataloging and duplicate handling. |
| 14 | SKIPPED | Backup and persistence after restart. This was deliberately omitted from the final session; prior testing was reported. |
| 15 | SKIPPED | Automatic reconnection after restart. This was deliberately omitted from the final session; prior testing was reported. |

**Session total: 13 PASS, 2 SKIPPED, 0 FAIL.** These two scenarios were deliberately omitted from this session and are retained as SKIPPED in its historical record. Earlier testing of both scenarios was reported. No device-specific details or install-versus-upgrade distinction have been inferred for this session.

## Follow-up of previously skipped scenarios (reported, 2026-11-16)

Both scenarios that were skipped in the session above were subsequently reported as rerun:

| Scenario | Result | Reported outcome |
| --- | --- | --- |
| Windows backup and persistence after restart | PASS | The previously skipped physical smoke scenario passed in the follow-up round. |
| Android/desktop automatic reconnection after restart | PASS | The previously skipped physical smoke scenario passed in the follow-up round. |

The latest aggregate across the 15 scenarios was reported as **15 PASS, 0 FAIL, 0 SKIPPED**. This cumulative status combines the original session's 13 reported passes with these two subsequently reported passes; it does not change the original session's 13 PASS / 2 SKIPPED record. Neither physical test round was independently observed for this report. The follow-up clarification does not specify whether these two reruns used the exact final release assets, and supplies no additional device or OS details.

## Configurable metadata provider registry

Implementation adds a central provider registry and a versioned root `config.json` for enabled states and lookup priority, with a per-user fallback when the portable root is read-only. Settings includes functional drag reordering and Restore Defaults. Lookup stops when title, author, genre, publisher, and publication year are available; edition, format, synopsis, and page count are optional enrichment. Google Books credentials remain in their existing separate file. Inventory Purge preserves provider configuration.

- `.venv\Scripts\python.exe -m pytest tests\test_provider_settings.py tests\test_metadata.py tests\test_booktopia.py tests\test_portable_lifecycle.py -q --basetemp=.pytest-tmp-provider-focused-final` — **91 passed**.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-provider-full-final` — **170 passed, 2 skipped**. Tk could not initialize because required Tcl/Tk files are missing; Settings drag/drop was not runtime-tested.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git reported configured LF-to-CRLF notices only.

## Direct ISBN fallback follow-up

- `.venv\Scripts\python.exe -m pytest tests/test_booktopia.py -q --basetemp=.pytest-tmp-direct-isbn-focused-final2` — **36 passed**.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-direct-isbn-full-final2` — **160 passed, 1 skipped**. The skipped Tk UI test could not initialize Tcl/Tk in this environment.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git emitted configured LF-to-CRLF notices only.

The `9780553290998` direct-fallback test uses synthetic HTML with a supplied ISBN, title, and author; its synopsis text is explicitly synthetic and no live response was captured. The test simulates the search HTTP error followed by the direct ISBN request resolving to the reported canonical URL. Previously reported browser observations remain the only live evidence for this listing; no live request for it was made in this environment. A live recheck of both the search and canonical URLs for `9780716736387` failed at DNS resolution (`[Errno 11001] getaddrinfo failed`), so the response code, redirect path, and error-body content remain unverified.

## Booktopia unavailable HTTP-response follow-up

- `.venv\Scripts\python.exe -m pytest tests/test_booktopia.py -q --basetemp=.pytest-tmp-booktopia-http-body-focused` — **33 passed**.
- `.venv\Scripts\python.exe -m pytest` — **97 passed, 61 setup errors** because pytest could not create `tmp_path` directories under the sandbox's AppData temp path.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-unavailable-listing-full` — **157 passed, 1 skipped**. The skipped Tk UI test could not load the installed Tcl/Tk `ttk/spinbox.tcl` file.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git emitted configured LF-to-CRLF notices only.

Live requests to the ISBN `9780716736387` search and canonical product URLs failed with `URLError: [Errno 11001] getaddrinfo failed`; the available web view also could not open either URL. Therefore the live HTTP status, redirect chain, and presence of a usable error response body remain unknown. The parser tests use only synthetic fixtures. The unavailable-product fixture now uses a generic synthetic ISBN and does not claim to represent the observed listing.

## Latest synopsis-policy changes

- `.venv\Scripts\python.exe -m pytest tests/test_booktopia.py tests/test_metadata.py -q --basetemp=.pytest-tmp-synopsis-policy-focused-final3` — **64 passed**.
- `.venv\Scripts\python.exe -m pytest tests/test_intake_ui.py -q -rs --basetemp=.pytest-tmp-synopsis-policy-intake-final2` — **18 passed, no skips**.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-synopsis-policy-full-final2` — **155 passed, no skips** in 19.27s.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git emitted only configured LF-to-CRLF notices.

## Coverage and behavior

Open Library tests confirm title, author, publisher, publication year, and page count remain available while edition descriptions, notes, excerpts, and linked-work descriptions never populate Book Details/Synopsis. The linked-work API request is no longer made solely to retrieve a synopsis. ISBN `9780716736387` has a deterministic regression for the observed bibliographic notes.

Booktopia tests use mocked responses and synthetic HTML fixtures, not captured site responses. They verify explicit tab-to-panel relationships, rejection of a tab ID without a relationship, panel text taking precedence over structured bibliographic notes, filtering author/review/recommendation sections, rejection of generic meta descriptions and purchase copy in matching Book JSON-LD, safe empty synopsis results, ISBN aliases, matching-product checks, unavailable-product status, and HTTP/network error distinctions. The existing `9780140449136` and `9781923058507` cases use synthetic fixtures to test matching synopsis extraction; their earlier manual GUI checks are separate observations and do not make the fixtures captured responses. The unavailable-product behavior uses a generic synthetic ISBN fixture, not `9780716736387`. No captured Booktopia response for the unavailable `9780716736387` page is available.

The previous Booktopia parser collected unqualified body `itemprop="description"`, schema.org descriptions, and generic `description`/Open Graph metadata, without identifying a Description tab's associated panel. That allowed bibliographic notes and retail SEO text to be treated as Book Details. The revised parser only trusts a panel when the identified tab explicitly references it, or a matching schema.org Book description after filtering recognized note and retail boilerplate patterns. Unassociated `itemprop="description"` and generic meta descriptions are ignored. If no usable synopsis exists, it leaves the field empty. A matching page marked with an explicit unavailability message or structured `OutOfStock`, `Discontinued`, or `SoldOut` state reports `Product unavailable`. For HTTP error responses, the bounded HTML body is parsed only when the final URL is the requested ISBN's canonical product URL; metadata is accepted only with matching page ISBN evidence and supported values. Error pages that do not meet those checks retain their provider-error status.

## Live investigation limits

No raw current Booktopia HTML or sanitized live capture was available in the development environment. The web-rendered indexed text snapshot for [Crime and Punishment, ISBN 9780140449136](https://www.booktopia.com.au/crime-and-punishment-fyodor-dostoyevsky/book/9780140449136.html) (crawled 1.1 years ago) and [The Strength of the Few, ISBN 9781923058507](https://www.booktopia.com.au/the-strength-of-the-few-james-islington/book/9781923058507.html) (crawled two weeks ago) shows substantial text beneath a Description label, but the transformed snapshots do not expose HTML attributes or response timing. They cannot establish whether the text is in the initial HTTP response, a hidden panel, embedded structured data, or a later browser request. The current page for [The Triumph of Evolution, ISBN 9780716736387](https://www.booktopia.com.au/the-triumph-of-evolution-niles-eldredge/book/9780716736387.html) could not be read through the available web view, and direct requests failed DNS resolution. Thus the live response status, redirect chain, and presence or absence of usable error-body HTML remain unverified; the prior synthetic test is no longer presented as evidence about that listing.

The extraction change is **not yet verified against Booktopia's actual live tab-to-panel markup**. The synthetic fixtures prove the relationship-based parser and rejection policy only. Do not treat them as captured evidence or claim that live synopsis extraction is confirmed. A sanitized current response or inspected relationship from a browser is still needed to verify the actual selector and availability signal. If the page structure does not expose a relation supported by the parser, Book Details will remain empty rather than use generic text.

The integration remains best-effort and subject to site changes and access policies. No schema or runtime dependency changes were made. The rest of the suite covers catalog validation, sales and status transitions, backup/restore, portable paths and migration, Trash and photo lifecycle, recovery, verification, callbacks, and intake UI behavior. Manual native-Windows GUI acceptance remains pending.

## Archive.org metadata provider integration

- `.venv\Scripts\python.exe -m pytest -q tests\test_archive_org.py tests\test_provider_settings.py tests\test_provider_diagnostic.py tests\test_metadata.py tests\test_booktopia.py --basetemp=.pytest-tmp-archive --tb=short` — **136 passed, 13 skipped**.
- `.venv\Scripts\python.exe -m pytest -q --basetemp=.pytest-tmp-archive --tb=short` — **364 passed, 14 skipped, 4 failed**. The failures are existing missing-bundled-logo failures in `test_app_callbacks.py` and `test_resources.py`; `assets/generalists_bookshop_logo.png` is absent from this checkout.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git reports configured LF-to-CRLF notices only.

The Archive.org provider is registered after Google Books and before Booktopia. Fresh settings use that order; a legacy saved order is retained and Archive.org is appended as enabled when absent. The existing registry-driven Metadata Sources priority list and ISBN Lookup Test expose Archive.org. Search requests only identifier, title, creator, publisher, year, edition, and description for up to ten results. Distinct records are kept separate, and ambiguous candidates are checked by item metadata for the requested ISBN (or valid ISBN-10/13 equivalent), up to three records.

The normal `run_bookledger.bat` launcher opened the application. Manual inspection showed Archive.org in the enabled provider list and independent diagnostic selector; an Archive.org diagnostic run reported a provider lookup error and 0.04 seconds because DNS resolution is unavailable. Direct live requests for all four requested ISBNs likewise failed DNS resolution before receiving an Archive.org response. Consequently, no live candidate quality, description, or server timing is confirmed. Mocked tests cover candidate selection, exact ISBN verification, mapping, errors, timeouts, configuration migration, registry order, and diagnostic fields.

## Poster creation implementation

- `.venv\Scripts\python.exe -m pytest --basetemp=.pytest-tmp-poster tests\test_posters.py tests\test_app_callbacks.py tests\test_uuid_backup_restore.py tests\test_portable_lifecycle.py -q -rs --tb=short` — **69 passed, 1 skipped**.
- `.venv\Scripts\python.exe -m pytest --basetemp=.pytest-tmp-poster -q -rs --tb=short` — **319 passed, 13 skipped**. Skips require the complete Tcl/Tk library or a display; this Python environment is missing Tk files such as `ttk/sizegrip.tcl` and `ttk/scrollbar.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git emitted configured LF-to-CRLF notices only.

Automated tests cover schema v8 migration, preset persistence and sequencing, shared background cleanup, relative background resolution and fallback storage, title and price formatting, normalized element geometry, PNG export, backup/restore of templates and poster files, read-only application-assets restore fallback, and purge preservation of unrelated files. Visual inspection and a real launcher/UI smoke test were not possible because Tcl/Tk is incomplete in this environment.

## Mobile connectivity completion (2026-11-02)

- `.venv\\Scripts\\python.exe -m pytest tests\\test_mobile_network.py tests\\test_credential_protection.py tests\\test_mobile_connection.py -q` — **32 passed**.
- `.venv\\Scripts\\python.exe -m pytest -q -rs` — **443 passed, 18 skipped**. All skips require the complete Tcl/Tk library; this environment lacks `ttk/sizegrip.tcl`. The four missing bundled-logo failures are resolved by the intended blank-logo behavior.
- `flutter analyze` — passed with no issues.
- `flutter test` — **54 passed**.
- `dart format --output=none --set-exit-if-changed lib test` — **24 files checked, 0 changed**.
- Android `assembleDebug` — **BUILD SUCCESSFUL** with Android Studio JBR, one Gradle worker, Kotlin in-process, and Kotlin incremental compilation disabled.
- `git diff --check` — passed; Git emitted configured LF-to-CRLF notices.

On the Poco X6, the Android secure-storage write/read probe passed. The client initially rejected its own API paths because its allowlist contained escaped prefix text. After that correction, the desktop returned HTTP 400: Dart had sent a chunked JSON body while the Python handler required `Content-Length`. Setting the byte length fixed the request. QR pairing and manual pairing then both completed; the desktop showed the paired device, authenticated reconnect succeeded, the token survived a full app force-stop/relaunch, and connection recovered after desktop restart and Wi-Fi interruption/recovery. Logs report status/phase only and do not include pairing credentials or device tokens.

The desktop DNS-SD service advertised on the tested Wi-Fi network. Changed-IP recovery has automated ordering coverage, but an IP change was not reproduced on the Poco, so Android NSD discovery after an actual DHCP change remains unverified. Windows Mobile Hotspot pairing and multicast discovery were not physically tested. No Windows Firewall rules were modified. The configured shop logo remained visible; the logo file itself was left untouched.

## Milestone 5 mobile transfer and desktop cataloging (2026-11-15)

- Targeted staging/catalog regression run: `.venv\\Scripts\\python.exe -m pytest tests/test_mobile_incoming.py tests/test_catalog.py tests/test_posters.py -q` — **88 passed**.
- Full Python suite: `.venv\\Scripts\\python.exe -m pytest -q` — **449 passed, 18 skipped**. Skips are Tk/UI tests requiring unavailable Tcl/Tk components.
- `flutter analyze` — **no issues**.
- `flutter test` — **59 passed**.
- `dart format --output=none --set-exit-if-changed lib test` — **24 files checked, 0 changed**.
- Android debug APK: Flutter's `build apk` wrapper hit the known Kotlin incremental-cache cross-drive issue; direct Android Studio JBR Gradle `assembleDebug` succeeded with Kotlin in-process, incremental compilation disabled, and one worker.
- `git diff --check` — passed.

Automated tests cover validated and idempotent staging, duplicate/nullable ISBNs, batch ordering and readiness, transfer callbacks, recovery after restart, and preserving the incoming UUID through durable catalog save. Physical Poco X6 end-to-end transfer/cataloging and native Tk UI interaction were not performed in this turn. No transfer retry behavior was tested against a live desktop/device pair.

## Catalog sorting direction toggle (2026-11-17)

- `.venv\Scripts\python.exe -m pytest -q tests/test_app_callbacks.py -k catalog_sort` — **3 passed**.
- `.venv\Scripts\python.exe -m pytest -q tests/test_app_callbacks.py tests/test_catalog.py` — **130 passed, 1 skipped**.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **497 passed, 19 skipped, 1 failed**. The failure is `test_photo_preview_and_manual_metadata_values_are_preserved`, where the Tk photo preview did not resize after a window geometry change; the same assertion reproduced in isolation and was observed during earlier preview testing. Skips require missing Tcl/Tk files, including `init.tcl`, `ttk/utils.tcl`, and `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git reports configured LF-to-CRLF notices only.

Catalog sorting tests cover Title, Copy ID, and Price in both directions, case-insensitive title comparison, numeric keys, explicit Copy ID tie-breaking, empty and single-row inputs, active filter forwarding, re-sorting refreshed records, direction toggling, and sort preference retention across navigation. The incomplete Tcl/Tk runtime prevented visual verification of the arrow control and its tooltip in the running desktop UI.

## Catalog card second-line clipping (Issue #12 follow-up, 2026-11-17)

- `.venv\Scripts\python.exe -m pytest -q -rs tests/test_catalog_card_text.py tests/test_app_callbacks.py tests/test_catalog.py` — **136 passed, 1 skipped**; the skipped pre-existing display test could not load Tcl/Tk `init.tcl`.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **504 passed, 19 skipped**. Two Tk UI tests could not load Tcl/Tk files; 17 provider diagnostic UI tests require `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git reports configured LF-to-CRLF notices only.

The new widget geometry test passed in the focused run. It checks the measured two-line `ttk.Label` request—including descenders—fits the text area and that short and truncated values keep equal text-area and card heights. Full-suite execution later skipped that Tk test because `tk.tcl` was unavailable. In the available Tk runtime, a 17 px line spacing yielded a 34 px two-line frame while the actual two-line label requested 38 px; the card area now uses the active font/theme label's measured request instead of line spacing alone. Full desktop visual inspection remains pending.

## Catalog card text layout (Issue #12, 2026-11-17)

- `.venv\Scripts\python.exe -m pytest -q -rs tests/test_catalog_card_text.py tests/test_app_callbacks.py tests/test_catalog.py` — **136 passed, 1 skipped**. The skipped display test could not load Tcl/Tk `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **505 passed, 18 skipped**. One UI test could not load `init.tcl`; 17 provider diagnostic UI tests require the missing `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed; Git reports configured LF-to-CRLF notices only.

Pure text tests cover one-line, two-line, overflowing, long unbroken, and empty values. A Tk geometry test passed for mixed short and long text, confirming two-line areas and equal overall card heights; database tests confirm complete title and author values remain in Catalog and More Details. A full app visual review was not performed.

## v1.1.0-rc1 candidate preparation (2026-11-17)

Exact artifacts and evidence are recorded in `docs/RELEASE_CANDIDATE_v1.1.0-rc1.md` and `dist/v1.1.0-rc1/evidence/`.

- `.venv\Scripts\python.exe -m pytest tests\test_release_version.py tests\test_portable_packaging.py -q` — **6 passed**.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-rc1-full` — **516 passed, 18 skipped, 1 failed**. `test_photo_preview_and_manual_metadata_values_are_preserved` failed because the preview height did not grow after geometry resize. An isolated rerun also failed at that assertion. No source or assertion was changed. Skips require missing Tcl/Tk display files.
- `.venv\Scripts\python.exe -m pytest tests\test_uuid_backup_restore.py tests\test_catalog.py -q -rs --basetemp=.pytest-tmp-rc1-migration-backup` — **83 passed** on disposable test data.
- `flutter test --reporter expanded` — **126 passed, 0 failed, 0 skipped**.
- `flutter analyze` — **no issues**.
- `dart format --output=none --set-exit-if-changed lib test` — **35 files, 0 changed**.
- `git diff --check` — passed; configured LF-to-CRLF notices only.
- Production-signed APK built and verified against the historical production certificate. Release notices and resolved Android license graph were inspected; see `THIRD_PARTY_NOTICES.md` and the candidate evidence inventory.
- One-file and fallback ZIPs passed integrity and composition checks. Their embedded APK hashes match the standalone APK. Both were launched from disposable extractions for 12 seconds and closed; no physical acceptance device was used.

Candidate assessment remains **BLOCKED for release approval** because of pending physical transfer and upgrade checks, and known session-only Android capture state. No candidate APK was installed.

## Photo-preview resize test diagnosis (2026-11-18)

`test_photo_preview_and_manual_metadata_values_are_preserved` had asserted that a portrait thumbnail's pixel height must grow when the form height increases at fixed width. This expectation was incorrect: `Image.thumbnail` preserves aspect ratio and fits within both preview bounds, so the unchanged preview width can remain the limiting dimension. The Tk `<Configure>` binding and `_fit_photo_preview` behavior are unchanged. The test now checks the resulting image remains within the actual preview bounds and retains its source aspect ratio, including after requested form resizes. No timer or arbitrary wait was added.

- Focused preview test, five consecutive runs: **5 passed**.
- Related `test_intake_ui.py` and `test_app_callbacks.py`: **92 passed, 1 skipped** on one run. A later run had **92 passed, 1 failed** in the separate minimum-size GUI test (`body_height == viewport_height == 769`); the preview test passed.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-57a-full`: **516 passed, 18 skipped, 1 failed** in `test_pairing_consumes_expiring_credential_and_authenticates_device`. That mobile-connection test passed in three consecutive isolated reruns.
- `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-57a-full-rerun`: **514 passed, 19 skipped, 2 failed** in the separate minimum-size geometry assertion and the preview test's assumption that the window-manager resize request necessarily increases the mapped preview. The preview geometry request may be constrained in the integrated test display.
- Final full suite after the assertion correction: **517 passed, 17 skipped, 1 failed**. The sole failure was again the separate minimum-size geometry test, with body and viewport both measured at 769 px. The target preview test passed.

Classification: the original pixel-height assertion was a **test defect**; the additional whole-suite resize variability is **window/display geometry sensitivity**. Automated runs do not establish physical Windows visual acceptance. No production code changed; candidate artifacts were not rebuilt or altered.

## Reported physical acceptance (recorded November 18, 2026)

The November 18 physical-test report records PASS using accepted v1.1.0-rc1 for Windows portable execution; APK export; Pairing, Forget Pairing, Unpair and reconnection; multiple-instance blocking; Purge with default Clam preserved; all backup/restore features; Android camera controls; Sales, voids, reports and status transitions; updated desktop layout; poster creation; Single Entry including edge cases; and Bulk Entry including partial and full queues. These results are reported, not independently observed. Device/build details and separate fallback physical testing were not supplied.

Production upgrade PASS was reported after first installing the historical production-signed v1.0.0 APK, then installing the exact rc1 APK over it. Android presented an update confirmation and installation succeeded. Post-upgrade settings and pairing persistence were not separately reported as verified.

The remaining display-sensitive minimum-size geometry assertion was accepted as a non-blocking release exception based on reported physical layout testing. The automated suite remains 517 passed, 17 skipped, 1 failed; it is not fully passing. The original preview failure was a corrected test defect; production preview code was unchanged. The transient mobile-connection failure passed three isolated reruns. Session-only pending captures and the prior unreproduced startup ANR remain disclosed limitations.

## Publication and independent verification (November 18, 2026)

BookLedger v1.1.0 is published at https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.1.0 as a stable release (not draft/prerelease). Annotated tag object `794954ae76d052bfbeae196a9396a26e60afeca3` peels to reviewed commit `01dc3990e9fa321e5cf2f815ce509d5a3736e9ac`. The reviewed source was committed and pushed before tag creation and publication.

All four public assets were downloaded independently and SHA-256 verified against final staging and the published manifest. Sizes: Portable 60,133,742 bytes; Fallback 60,982,251 bytes; APK 71,633,402 bytes; SHA256SUMS.txt 317 bytes. Candidate binaries were not rebuilt or modified. Historical v1.0.0 release metadata and its asset records exactly match the pre-publication snapshot. Evidence and downloaded bytes are retained under ignored `build/release58-verification/`.

The accepted automated exception remains 517 passed, 17 skipped, 1 failed (display-sensitive minimum-size assertion); physical acceptance remains documented as reported testing. Session-only pending captures, the prior unreproduced ANR, and unverified post-upgrade settings/pairing persistence remain disclosed. No fresh automated or physical test run is implied by publication verification.

### Historical ANR context clarified (November 18, 2026)

The earlier ANR report concerned a Poco X6 experiencing lag while rapid charging and connected to a PC through TwinDesk. No ANR was reproduced during the subsequent audit, and no root cause has been established. These circumstances are context, not a confirmed explanation or an active verified defect. Historical observations and test results above remain unchanged.

## Configurable currency and SRP investigation (2026-11-20)

- `.venv\Scripts\python.exe -m pytest tests/test_currency.py tests/test_posters.py tests/test_app_callbacks.py -q -rs` — **97 passed, 1 skipped**. The skip requires complete Tcl/Tk libraries that are missing from this Python installation.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **534 passed, 18 skipped**. All skips are Tk UI/display checks unavailable with the installed incomplete Tcl/Tk runtime; no tests failed.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `git diff --check` — passed.
- Read-only Frankfurter v2 smoke requests for PHP/USD and USD/PHP on November 20 returned the documented pair/rate/date shape with observation date 2026-11-20. The supported-code list was checked against `/v2/currencies`. These checks establish response compatibility at that time, not continuing service availability.

Automated rate tests use mocked responses. A single database conversion containing 100 copies, 120 sale-history rows (including voided sales), and 2 SRPs made **one** rate request. Tests cover two-decimal formatting across all 20 codes, decimal half-up rounding, zero and overflow rejection, empty-library changes, Yes/No/Cancel routing, explicit differing source/destination, rate reuse and stale rejection, offline, timeout and malformed responses, transaction rollback, config-write interruption/reconciliation, schema v12 migration without numeric changes, backup/restore of currency/cache/audit state, and purge to PHP. Existing reporting and poster tests pass in the full run.

Live Google Books ISBN checks were rate limited (HTTP 429). The three read-only Booktopia product snapshots matched paperbacks but only one displayed supplier RRP; no documented extraction permission or API was found. Open Library, Archive.org, Big Book API, and Hardcover did not document a usable publisher retail-price field. Automated SRP remains empty; manual SRP remains informational. Physical edition coverage, retailer extraction permission, native Settings rendering, and broader desktop visual behavior were not verified. Refer to the currency source review in `docs/ARCHITECTURE.md` for the source-by-source findings and primary references.

## Update workspace and desktop navigation (2026-11-21)

The desktop **Update** page now sits directly below About and uses the bundled update SVG. It replaces the update popup with an embedded workspace page; Check Again and Open Release Page remain at the bottom. Leaving the page cancels its Tk polling callback while the daemon worker can only write to its private queue. Returning creates a fresh page and starts a new check. The application banner opens the repository and supports keyboard focus, Enter and Space; the standalone Visit GitHub link is gone. The canonical version is at the far right of the persistent workspace footer. The configurable shop logo and left-anchored mobile pairing status remain in the sidebar. Release-note text colors now follow the active ttk theme.

- `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_app_callbacks.py tests/test_resources.py -q -rs` — **124 passed**.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **657 passed, 18 skipped, 1 failed**. The failure is the existing `tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable`: its requested `960×700` resize remained at `1120×826` in both full-suite runs. Two isolated reruns of that test also failed, leaving the window at `1120×850`; the window manager did not apply the requested size. The intake form and its test were not changed. The new main-shell geometry regression passed at `1000×650` and `960×700`.
- The 18 skips are Tk checks blocked by missing Tcl/Tk files: one cannot load `tk.tcl`, and 17 provider-diagnostic checks require the missing `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed. `git diff --check` — passed (Git reported normal LF-to-CRLF working-copy notices).
- Native Windows source run used a separate temporary library and profile. The embedded page, navigation, footer, banner, pairing-status placement, and release notes were visually reviewed in Light and Dark themes. The live stable check returned v1.1.0 and said no newer stable release was available; Check Again worked. Clicking the banner opened the official repository in Brave. The release notes followed both themes. These checks did not use a frozen package.

The isolated test library and profile were kept separate from existing BookLedger data. No Android files, release assets, GitHub issues, commits, or remote refs were changed. Frozen-package behavior, an actual forced-size native window review, and a native offline-network simulation were not checked in this run.

## Intake-form minimum resize diagnosis (November 21, 2026)

The recurring `test_form_minimum_size_keeps_scrollable_content_reachable` failure was a test-harness timing problem, not a reproduced layout defect. The test changed the transient dialog's parent to `400×300` and immediately requested a `960×700` dialog size. Tk delivers Windows geometry changes asynchronously. The child dialog's existing `<Configure>` wait handled its own resize request, but the fixture did not first wait for the parent window-manager event. The test now waits for the parent to report the requested `400×300` size before requesting the child resize. The child must still reach exactly `960×700`; all prior scrollability, field alignment, preview sizing, and button reachability assertions remain in place. No production code or minimum-size requirements changed.

An isolated geometry replica reported a `1920×1080` screen, Tk scaling `1.333333`, and Windows DPI `96` (100% display scaling). The BookForm window was in normal state, transient to the root, held the expected Tk grab, was resizable in both dimensions, and had minimum size `960×700`; its reported maximum was `3844×1061`. Its requested size initially remained at `1120×850`, then a matching `960×700` `<Configure>` arrived about a quarter-second later. This confirms asynchronous WM geometry delivery; it does not demonstrate a platform-imposed 1120-pixel minimum. In the normally launched application using an isolated library/profile, manual resizing reached the narrow supported width; scrolling the form exposed the Save, Clear, and Cancel controls. This was a visual native check, not evidence of an exact native `960×700` client size.

- The minimum-size regression with parent-event synchronization: **10 consecutive isolated runs passed**.
- `.venv\Scripts\python.exe -m pytest tests/test_intake_ui.py tests/test_app_callbacks.py -q -rs` — **105 passed, 1 skipped**. The skip could not initialize Tk because `init.tcl` is missing from the installed Python runtime.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **657 passed, 19 skipped, 0 failed**. Skips are Tk/display checks blocked by missing `init.tcl`, `tk.tcl`/`ttk/scrollbar.tcl`, or `ttk/sizegrip.tcl` files in the installed runtime.

Earlier November 21 full-suite and isolated failures (the child remained `1120×826` or `1120×850`) are retained above as historical results. The event-order correction was followed by ten passes and a passing full suite; test/display timing can still vary across Windows environments. The standalone geometry run and native UI run used disposable test data and did not touch the user's library.

## Verified update downloads (November 21, 2026)

Current source builds can download and verify eligible release packages without installing or replacing application files. Windows accepts only the ZIP matching the running frozen package; Android accepts only an eligible production-signed build. Both stream to isolated staging storage, enforce HTTPS host/redirect and size constraints, verify the exact release asset against `SHA256SUMS.txt`, and retain the verified file. Windows ZIPs also receive path, layout, size, CRC, and protected-user-data checks. Cancellation and failure remove only the operation's incomplete file. Android signing identity, package name, and version code remain for a separate install workflow.

The public latest stable release was v1.1.0, equal to the current installed/source version. Its release metadata listed the APK (71,633,402 bytes), Windows portable ZIP (60,133,742 bytes), fallback ZIP (60,982,251 bytes), and `SHA256SUMS.txt` (317 bytes). Release metadata and the GitHub asset redirect host were inspected, but no release payload was downloaded: there was no newer eligible version, and source/debug builds cannot use the production download flow. No live package transfer, production-signature continuity, installation, or native-device download was verified.

- `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_update_download.py tests/test_update_archive.py -q -rs` — **63 passed, 1 skipped**. The skipped UI test could not load Tcl/Tk `init.tcl`.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **674 passed, 18 skipped, 0 failed**. One Tk test could not load `tk.tcl`; 17 provider diagnostic UI tests require the missing `ttk/sizegrip.tcl`.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed. `git diff --check` — passed; Git emitted only configured LF-to-CRLF working-copy notices.
- `flutter test test/update_service_test.dart test/update_check_action_test.dart --reporter expanded` — **36 passed**.
- `flutter test --reporter expanded` — **162 passed, 0 failed, 0 skipped**.
- `flutter analyze` — **21 informational deprecations** for existing `package:flutter/material.dart` imports across application and test files; no warnings or errors.
- `dart format --output=none --set-exit-if-changed lib test` — **39 files checked, 0 changed**.
- `flutter build apk --debug` — passed; the debug APK was not installed. The build reports future Gradle/AGP/Kotlin minimum-version warnings from the configured toolchain; see the Android development notes above.

Download tests use synthetic releases and transport fixtures. They cover stream integrity, exact release identity and asset name, case-insensitive manifest duplicates, HTTPS redirect policy, cancellation, bounded sizes, low storage, partial-file cleanup, and preservation of unrelated library files. They do not prove a live release transfer or installer behavior. The desktop source session reports the current v1.1.0 release as up to date, so its real download control is ineligible.

## Simplified update installation workflow (November 21, 2026)

The Windows Update page now displays manual upgrade steps after ZIP verification. Portable instructions replace only `BookLedger.exe`; Fallback instructions replace `BookLedger.exe` and its complete `_internal/` directory together. Both require extracting to a new folder, backing up first, preserving `data/`, `backups/`, configuration and custom files, and avoiding whole-ZIP extraction over a populated app folder. The updater still performs no Windows replacement or rollback.

Android now offers **Install Update** after download verification and native APK inspection confirm the private staged file's SHA-256, package `com.bookledger.mobile`, and a version code higher than the installed build. An explicit confirmation warns that unsent captures may be lost. Native handoff uses Android's package installer and a read-only `FileProvider` URI; the manifest declares `REQUEST_INSTALL_PACKAGES`, and missing per-source permission opens Android settings. The installer retains normal user approval. The app reports success only if the result returns and PackageManager confirms the requested version. Cancellation, permission denial, unavailable installer, and invalid APK paths leave app data untouched. No pending captures are automatically deleted.

Checks run:

- `.venv\Scripts\python.exe -m pytest tests/test_updates.py -q -rs` — **37 passed, 1 skipped**. The skipped Tk test could not initialize the installed Tcl/Tk runtime (`tcl_findLibrary` unavailable).
- `.venv\Scripts\python.exe -m pytest -q -rs` — **676 passed, 17 skipped, 1 failed**. The failure was `tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable`: after the requested `960×700` resize, the window remained `1120×826`. This is the previously observed display/window-manager geometry assertion, not an update test. Seventeen provider-diagnostic Tk tests were skipped because `ttk/sizegrip.tcl` is missing.
- `.venv\Scripts\python.exe -m compileall -q src tests` — passed.
- `flutter test test/update_service_test.dart test/update_check_action_test.dart --reporter expanded` — **43 passed**. Installer UI coverage includes wrong package, same version code, rejected APK inspection, explicit capture warning, cancellation, permission guidance, unavailable installer, and widget disposal during handoff.
- `flutter test --reporter expanded` — **169 passed, 0 failed, 0 skipped**.
- `flutter analyze` — **exit 1** with **21 informational `package:flutter/material.dart` deprecations**, and no warnings or errors. These are SDK import notices; analysis was not clean.
- `dart format --output=none --set-exit-if-changed lib test` — **40 files checked, 0 changed**.
- `flutter build apk --debug` — passed. Flutter warned that configured Gradle 9.3.1, AGP 9.1.1, and Kotlin 2.4.10 will soon fall below its supported minimum versions; no dependency changes were made.
- `git diff --check` — passed with configured LF-to-CRLF notices.

No Android device test was run: `adb` is not installed, and the current stable v1.1.0 release is not newer than the installed version. Tests mock the installer interface; the native package installer, production signature continuity, device permission screen, update result callback, pairing/settings persistence after a real upgrade, and pending-capture behavior during process replacement remain unverified. The debug APK was built but not installed. The new `REQUEST_INSTALL_PACKAGES` permission was not exercised on a device. Existing data and release assets were not changed; Issue #22, commits, and remote refs were not touched.

## Intake-form geometry regression (November 21, 2026)

On this Windows/Tk run, the isolated minimum-size test reproduced twice in five unmodified attempts: after the root's `400×300` Configure event, the transient form did not receive the requested `960×700` Configure event within the test's two-second failure timeout and remained at its previous `1120×850` size. A passing Configure trace showed the parent event followed by the child resize request and the child's `960×700` event. This supports a test-harness event-order race; no production layout defect was reproduced.

The regression test now drains pending idle and window events after confirming the parent geometry and before requesting the transient child's resize. It retains the exact `960×700` assertion and all scroll, field alignment, preview resizing, and button-accessibility checks.

- Isolated geometry regression before synchronization: **3 passed, 2 failed** in five consecutive attempts; both failures remained at `1120×850`.
- Isolated geometry regression after synchronization: **10 passed, 0 failed, 0 skipped** in ten consecutive attempts.
- `.venv\Scripts\python.exe -m pytest tests/test_intake_ui.py tests/test_app_callbacks.py -q -rs` — **105 passed, 1 skipped**. The skipped Tk case could not load `tk.tcl` dependencies (`entry.tcl` missing).
- `.venv\Scripts\python.exe -m pytest tests/test_updates.py tests/test_update_archive.py -q -rs` — **52 passed, 1 skipped**. The skipped Tk case could not load `ttk/progress.tcl`.
- `.venv\Scripts\python.exe -m pytest -q -rs` — **675 passed, 19 skipped, 0 failed**. Skips are Tk/display-dependent checks blocked by missing Tcl/Tk files, including `entry.tcl`, `icons.tcl`, and `ttk/sizegrip.tcl`.

These are automated results from the current Windows test environment. They do not establish behavior on other Windows display configurations or replace manual visual acceptance. No Android checks were repeated because no Android code changed.

## v1.2.0-rc1 physical acceptance (November 21, 2026)

All three staged rc1 artifact SHA-256 values were recomputed and matched `dist/v1.2.0-rc1/SHA256SUMS-rc1.txt`. The candidate ZIPs and APK were not modified. Windows tests used freshly extracted Portable and Fallback packages, isolated profiles and disposable libraries; covers were synthetic.

### Fresh Windows candidate checks

| Check | Portable | Fallback |
| --- | --- | --- |
| Fresh extraction, launch, version 1.2.0 display, normal exit | **PASS** | **PASS** |
| Intake, edit, search, and cover photo | **PASS** | **PASS** |
| Catalog | **PASS** | **PASS** |
| Inventory, Acquisitions, Sale History, Reports navigation | **PASS** | **SKIPPED** |
| Sales transaction and report-content accuracy | **SKIPPED** | **SKIPPED** |
| Description shortening | **PASS**; reviewed and selected in an unsaved form | **SKIPPED** |
| ISBN metadata | **PARTIAL**; Open Library and Archive.org returned fields, while Google Books and Booktopia reported provider/HTTP errors | **SKIPPED** |
| Currency change and conversion | **PASS**; isolated PHP-to-USD conversion updated the displayed amount | **SKIPPED** |
| Backup creation | **PASS** | **PASS** |
| Backup restore and restart persistence | **PASS**; restored disposable data/configuration and relaunched | **SKIPPED** |
| Single-instance enforcement | **PASS** | **SKIPPED** |
| Update page, release information and latest stable check | **PASS**; live check reported installed 1.2.0 and latest stable 1.1.0 | **SKIPPED** |
| Offline/network failure and minimum-window reachability | **SKIPPED** | **SKIPPED** |

The metadata and shortening dialogs were canceled after inspection, so neither changed the test library. The Fallback package's initial launch displayed a Windows Firewall prompt; it was canceled without changing firewall settings.

### Manual Windows package replacement

The v1.1.0 Portable and Fallback packages were extracted separately and given disposable books, synthetic cover photos and pre-upgrade backups. For Portable, only `BookLedger.exe` was replaced. For Fallback, `BookLedger.exe` and the complete `_internal/` directory were replaced together; the old runtime directory was preserved separately in the isolated test folder. In each case the rc1 app relaunched as v1.2.0, showed the existing book and cover, and retained the backup file. Both replacement paths **PASS** for the exercised data-retention checks.

Customized v1.1.0 settings were not changed before either replacement, and the pre-upgrade backups were not restored after replacement. Those checks are **SKIPPED**; the package tests establish book/photo/backup-file retention, not custom-setting migration or cross-version restore compatibility.

### Android in-place update

Wireless ADB identified an authorized POCO X6 5G (`23122PCD1G`) on Android 16/API 36. Before installation, production `com.bookledger.mobile` was v1.1.0+2, version code 2, and not debuggable. The candidate was v1.2.0+3, version code 3, min SDK 24 and target SDK 36. The pre-update installed APK and candidate signing certificate SHA-256 matched `539e4a74e133604ec420c1d3a19584200e2a926f19f0ba7b4652de0bb7a85f3d`. `/data` reported 226 GB available of 462 GB.

After explicit owner approval, `adb install -r` completed with `Success`. Package Manager reported `versionName=1.2.0`, `versionCode=3`, and the original `firstInstallTime`. A read-only pull of the installed base APK had SHA-256 `73cc232c1bed24cdf40f96b6d8e3b3c62b9ec774d02b9082d1e328db117a0752`, identical to the staged APK; `apksigner` reported the same certificate SHA-256 as the candidate. The app launched and displayed `BookLedger Mobile · v1.2.0`, and the About page displayed the same version. No uninstall or data clear was performed and no captures were created or modified.

The post-upgrade home page displayed `Not paired`. Because pairing status was not recorded before installation, this does not establish whether a previous pairing was preserved or lost. Existing settings and captures were not inventoried before or after the update. Settings update control, live release check, network-failure handling, repeated checks, light/dark presentation, capture transfer and in-app installer handoff remain **unverified**. The successful ADB replacement does not test the in-app installation flow. The previous status for this physical-test record was **Ready for Physical Acceptance**; see the final reconciliation below. No automated suites were rerun for this documentation update.

## v1.2.0-rc1 final acceptance reconciliation (November 21, 2026)

The owner reports no issues during additional manual testing. The scenarios were not itemized, so this report does not convert any earlier **PARTIAL**, **SKIPPED** or **unverified** result to **PASS**. The exercised Windows package replacements retained disposable books, photos and backups. The production Android package updated in place, launched as v1.2.0, and its installed APK bytes and signer matched the candidate.

No release-blocking defect was identified in the available automated results or the behaviors directly exercised on Windows and Android. Remaining nonblocking exceptions are incomplete Windows scenario coverage (including sales transactions, report accuracy, offline handling and minimum-window reachability), settings migration and cross-version backup restoration, and unverified Android pairing/settings/capture baselines and feature flows. The Android home page showed `Not paired`, but the pre-upgrade state is unknown. The desktop full suite recorded 18 Tcl/Tk skips. Flutter analysis exited 1 with 21 informational deprecations, no warnings and no errors. These limitations are suitable for an explicit release decision, but the owner must review the unchecked source/artifact checklist item and decide whether to accept them.

At this prepublication reconciliation, the disposition was **Ready for Release Approval**; approval and publication were still pending. No automated suites or physical checks were repeated during that documentation reconciliation.

## v1.2.0 final publication review — November 21, 2026

The accepted files under `dist/v1.2.0-rc1/` were rehashed and matched `SHA256SUMS-rc1.txt`. After owner approval of the corrected Portable and Fallback ZIPs, unchanged production APK, and new SHA-256 manifest for final artifact preparation, the final-named files were copied to `dist/v1.2.0/`. The accepted rc1 directory remains unchanged. Each final ZIP has the same member list and order as its accepted counterpart, passes CRC validation, and differs only in root `README.md` and `mobile/README.md`. The final APK is byte-identical to the accepted APK. The README discrepancy and correction are detailed in the candidate report.

Approved final asset identity at pre-publication review:

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `BookLedger-v1.2.0-Windows-x64-Portable.zip` | 60,220,092 | `154584d4a2485a74b96a9250d5481989cd49f4ca37e02a3e1e72abbfae148b5a` |
| `BookLedger-v1.2.0-Windows-x64-Fallback.zip` | 61,053,994 | `46839ebb5ebe26a4c330f27c69521b752e7d0d224f6b69f3308ed7af97a24da0` |
| `BookLedger-v1.2.0-Android.apk` | 70,915,414 | `73cc232c1bed24cdf40f96b6d8e3b3c62b9ec774d02b9082d1e328db117a0752` |
| `SHA256SUMS.txt` | 317 | `021c02de6d10d065e83d6a4920f1e971fdf5a38601121b7c9b6808e214739ed2` |

Fresh extraction and process-start attempts were made for both corrected Windows ZIPs. The executables remained running, but the available probe did not capture a visible window title; GUI launch confirmation remains **SKIPPED**, not passed, and the owner asked that this limitation remain documented. A further PowerShell window-enumeration command was rejected by execution policy before it ran. Previously recorded candidate launch and physical acceptance results remain evidence for the unchanged executable payloads, but do not substitute for visible confirmation of the corrected ZIPs. Both executables were byte-compared with accepted ZIP members and report FileVersion/ProductVersion `1.2.0`; the Fallback archive contains 1,038 files under `_internal/`. The APK reports package `com.bookledger.mobile`, version `1.2.0`, code `3`; `apksigner` verifies it and reports certificate SHA-256 `539e4a74e133604ec420c1d3a19584200e2a926f19f0ba7b4652de0bb7a85f3d`. No desktop or Flutter test suite was rerun because no application source changed. The final checksum manifest was independently recalculated from `dist/v1.2.0/` and matches the listed values.

At the end of final-artifact preparation, before publication, the candidate acceptance findings and physical-testing limitations remained unchanged. That preparation did not perform any commit, push, tag creation, issue update, asset upload, or GitHub Release. At that time, local `main` was at `7b64159e20d23abb90326a2911ed1b5f44802ea9`, one local commit ahead of `origin/main`; no new Git commit was made during preparation. The assets were then staged for a separate publication decision, with visible-window confirmation still skipped.

## v1.2.0 stable publication and independent verification — 2026-11-21

The stable [BookLedger v1.2.0 GitHub Release](https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.2.0) was published on November 21, 2026. The annotated tag object `8e4ae20ff0ddb83195bf239e60a66fce38ba004c` resolves to approved commit `3561873822e41c30aaa5445aa37fdaac7a4382c6`. During verification, local `main` and `origin/main` both matched that commit. The release is neither a draft nor a prerelease and GitHub reports it as the latest stable release.

All four public assets were independently downloaded to the ignored `build/v1.2.0-public-verification/` directory. Their sizes and SHA-256 values match the approved values and GitHub's reported asset digests; the public manifest entries match the three binary assets.

| Asset | Bytes | SHA-256 |
| --- | ---: | --- |
| `BookLedger-v1.2.0-Windows-x64-Portable.zip` | 60,220,092 | `154584d4a2485a74b96a9250d5481989cd49f4ca37e02a3e1e72abbfae148b5a` |
| `BookLedger-v1.2.0-Windows-x64-Fallback.zip` | 61,053,994 | `46839ebb5ebe26a4c330f27c69521b752e7d0d224f6b69f3308ed7af97a24da0` |
| `BookLedger-v1.2.0-Android.apk` | 70,915,414 | `73cc232c1bed24cdf40f96b6d8e3b3c62b9ec774d02b9082d1e328db117a0752` |
| `SHA256SUMS.txt` | 317 | `021c02de6d10d065e83d6a4920f1e971fdf5a38601121b7c9b6808e214739ed2` |

Both downloaded ZIPs pass CRC checks. The Portable archive has 75 entries under `BookLedger/`; the Fallback archive has 1,116 entries under `Fallback/`. The APK reports `com.bookledger.mobile`, version `1.2.0`, version code `3`; `apksigner verify` passed and reported production certificate SHA-256 `539e4a74e133604ec420c1d3a19584200e2a926f19f0ba7b4652de0bb7a85f3d`.

All 16 v1.2.0-tagged file, release-page, and asset URLs referenced by the root and Android READMEs returned HTTP 200. The release candidate report and checklist links also returned HTTP 200. The visible-window check of the corrected Windows ZIPs remains **SKIPPED**; previously recorded physical acceptance **PARTIAL**, **SKIPPED**, and unverified results remain unchanged. No application test suites were rerun for this documentation and publication verification work.

## CI foundation and desktop shell refresh — local verification

The starting checkout was clean on `main` at `ad3cd86c7f512acba71f87ac307b39e324eb881e`, matching the remote reference. There was no existing CI workflow or security policy. Python 3.14.6 x64 was installed, but `.venv/` and Flutter package metadata had been removed during intentional cleanup. The task recreated only the environments needed for verification: `python -m venv .venv`, followed by `.venv\Scripts\python.exe -m pip install -e ".[dev]"`, and locked Flutter dependency resolution. Application and package versions remain 1.2.0 / 1.2.0+3; v2.0.0 development is unreleased.

The desktop uses the declared development dependencies, including ttkbootstrap 2.2.10, Pillow 13.0.0, and pytest 9.2.0. These are distinct from the pinned Windows release-build requirements, which were inspected but not changed or used for packaging. No production build was made.

### Automated checks

Desktop commands ran from the repository root; Flutter and Dart commands ran from `mobile/`.

| Command | Actual result |
| --- | --- |
| `.venv\Scripts\python.exe -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py -q -rs --junitxml=build/phase1-baseline.xml` before edits | **104 passed, 2 skipped, 0 failed**. Skips were Tcl/Tk initialization failures. |
| `.venv\Scripts\python.exe -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py tests/test_status_colors.py -q -rs --junitxml=build/phase1-focused-final.xml` | **117 passed, 2 skipped, 0 failed**, with 22 dependency deprecation warnings. |
| `.venv\Scripts\python.exe -m pytest -q -ra --junitxml=build/phase1-desktop-final.xml` | **688 passed, 17 skipped, 0 failed**, with 24 dependency deprecation warnings. All 17 skips are provider diagnostic cases requiring unavailable `ttk/sizegrip.tcl`. An earlier passing full run recorded 687 passed and 18 skipped, including one additional Tcl/Tk initialization skip. |
| `.venv\Scripts\python.exe -m compileall -q src tests` | Passed. |
| `.venv\Scripts\python.exe -m pip check` | Passed: no broken requirements. |
| `flutter pub get --enforce-lockfile` | Passed; the committed lockfile was unchanged. |
| `flutter test --reporter expanded` | **169 passed, 0 skipped, 0 failed**. |
| `dart format --output=none --set-exit-if-changed lib test` | **40 files checked, 0 changed**. |
| `flutter analyze --no-fatal-infos` | Exit **0**, with **21 informational Material import deprecations**, no warnings or errors. Notices remain visible; warnings and errors remain fatal. |
| `actionlint .github/workflows/ci.yml` | Passed with actionlint **1.7.12**; the downloaded tool's SHA-256 was checked against its release manifest before execution. |
| `git diff --check` | Passed; configured LF-to-CRLF notices are informational. |

The new shell coverage exercises Clam, Flatly, Light and Dark at `1000×650` and `960×700`, plus a `1920×1080` case with doubled Tk point scaling. It checks navigation order, selected styling, text fit, header/search separation, banner keyboard activation, and footer containment with a maximum-sized shop logo and long status text. The dark shell's semantic status colors meet a 4.5:1 contrast check against both shell surfaces. Existing theme-persistence tests remain in the focused and full suites.

Earlier development runs are retained as failed evidence: the first expanded focused run had **116 passed, 1 skipped, 2 failed** in intake geometry and preview sizing; restoring Tk scaling left **116 passed, 2 skipped, 1 failed** in geometry. An initial full run had **685 passed, 19 skipped, 1 failed** in that geometry check. A replacement harness using raw Tk roots exposed stale ttkbootstrap Style state (**109 passed, 2 skipped, 8 failed**). The corrected shell harness uses a ttkbootstrap root with process-wide DPI activation disabled and restores its original Tk scaling. It does not change production startup. A comparison loading the original application and callback tests from the starting commit recorded **104 passed, 2 skipped**; an isolated unchanged intake geometry test also passed. The final focused and full results above include the exact original form assertions. No assertions were relaxed and no production form code changed.

Dependency warnings identify the retained `flatly` theme and the test harness's backward-compatible `hdpi` keyword as deprecated for a future ttkbootstrap 3.0. They were not suppressed, and no theme option or dependency floor was changed.

### Native appearance and preservation

A scripted native Windows app review used a disposable library, synthetic cover and record, and isolated configuration/profile paths. All nine navigation commands were exercised in each supported theme. Theme changes were saved and read back from the disposable configuration. Dashboard, Catalog, Inventory, Settings, and Add Book screenshots were captured; the form was opened, populated with unsaved sample text, and canceled. Common `1280×800`, minimum `1000×650`, and narrower `960×700` layouts were inspected. The narrower harness size does not change the application's `1000×650` minimum. The callback-error collector remained empty. A foreground native-window inspection also confirmed the dark shell and keyboard focus presentation.

The 100%/200% automated cases use process-local Tk point scaling; Windows display settings were not changed. They verify shell geometry, not every page at real 200% Windows scaling. Existing fixed-width tables, form/canvas colors, and dense Settings controls remain subject to manual display acceptance and the deferred responsive-layout work. This task does not implement a Catalog card redesign or claim full accessibility acceptance for every existing page. Screenshots containing disposable pairing information are local diagnostics only and are not suitable for public documentation.

The final diff contains no Android source, Flutter lockfile, SQLite schema, service/business logic, pairing protocol, update implementation, or release-packaging changes. Flutter regenerated two Windows plugin-registration files during dependency restoration; those incidental edits were removed from the final diff. No production library or device was used.

### CI and security documentation

The workflow has separate Windows Python 3.14 and Ubuntu Flutter 3.50.0 jobs, pull-request/push triggers for `main`, manual dispatch, read-only contents permission, timeouts, and cancellation of superseded runs. Editable installation preserves package-metadata tests. Pytest reports pass/failure/skip counts and writes JUnit diagnostics, uploaded even on failure. No signing, release, deployment, device, or credential step is present. Action versions and setup inputs were checked against upstream sources. This is local workflow validation; **no hosted GitHub Actions run has occurred for this change**.

GitHub's read-only private-vulnerability-reporting endpoint returned `enabled: false`. The owner supplied `rom.areola@gmail.com` as the private reporting route for `SECURITY.md`; no repository setting was changed and no test email was sent. The policy identifies v1.2.0 as the latest stable release, avoids response-time guarantees, and preserves the documented unencrypted local HTTP, plaintext configuration/backup, stored-token protection, session-only capture, and update-checksum limitations. README, architecture, progress and policy text were reviewed against the coding-documentation-companion guidance, implementation, privacy notice and update guide. Relative-link checks passed.

Hosted CI execution, real 200% Windows display scaling, Android hardware/camera/transfer acceptance, signed upgrades, and a positive update to a later stable release remain unverified. No commit, push, release action, GitHub setting change, or production-data change was performed.

## First hosted CI run and desktop geometry corrections (December 26, 2026)

[CI run #1](https://github.com/hectordoesgorug/BookLedger/actions/runs/51822967323) at commit `977c0cbd0c449109e2343eba952a42a55a413554` reported **686 desktop tests passed, 17 skipped, 2 failed**. The Flutter companion job passed its dependency resolution, tests, formatting and analysis. The Windows job log identifies Windows Server 2025 (`windows-2025-vs2026`, image `20261213.340.1`) and CPython 3.14.11 x64. The unbounded editable install resolved the same package versions as the earlier local environment, including ttkbootstrap 2.2.10, Pillow 13.0.0, qrcode 8.3.1, zeroconf 0.154.1 and pytest 9.2.0. The runner's actual screen geometry, Tk scaling and viewport dimensions were not recorded in that run.

The Catalog real-widget test requested a 1280×800 window and asserted three columns, but observed two. The form test requested 1120×826 and observed 1008×700 after its configuration wait. Both observations are consistent with window-manager size limits, with asynchronous configuration also a possible contributor to the Catalog failure. The original tests passed locally in the unconstrained 1920×1080 desktop environment (2 passed). No production layout defect was demonstrated. The hosted display limits remain an inference from the failures until the new diagnostics run there.

The corrected tests share an exact client-size assertion with a bounded Configure-event wait. Requested dimensions are limited by the window manager's reported maximum and the application's minimum before issuing the request. Actual dimensions must match that independently determined target. Diagnostics record the requested, target and actual sizes, min/max limits, screen size and Tk scaling. The Catalog test also checks the canvas width against the actual shell allocation, fixed 250px card widths, exact grid positions and left alignment. The existing display-independent test checks the two-to-three column threshold at 791/792px and the four-column threshold at 1056px. The form still requires its exact 960×700 minimum, scroll region, field alignment, reachable action buttons and contained preview/status panels. Preview height must strictly grow whenever the client height grows, and remain consistent when a display limit holds the height constant. Both tests now also exercise an explicit 1008×700 window maximum without changing the system display configuration.

The local display probe recorded Tk 8.6.15, scaling 1.3333, a 1920×1080 screen and a 1924×1061 reported maximum client size after mapping. In the focused run, the Catalog's native 1280×800 request produced a 1009px canvas and three columns. With the test maximum, the same request produced a 1008×700 client, a 737px canvas and two columns. The constrained form reproduced the hosted 1120×826 to 1008×700 size difference, reached 960×700, and passed the scrolling, alignment and control-containment assertions. On the native display the form's client/preview height samples were `(700, 501)`, `(826, 627)`, `(850, 651)` and `(900, 701)`. At the simulated limit all four samples were `(700, 501)`. Larger physical window coverage is limited by available display geometry on the hosted runner.

The Windows CI install now uses `python -m pip install -c requirements-windows-build.txt -e ".[dev]"`, reusing the existing release constraints while keeping editable metadata and the declared pytest extra. This aligns runtime and PyInstaller inputs with the release pins without adding a separate lockfile or packaging step. Python stays on the 3.14 patch line, and test-only dependencies such as pytest still resolve from the declared bounds. A clean local environment resolved ttkbootstrap 2.2.3, Pillow 12.3.0, qrcode 8.2, zeroconf 0.153.0 and pytest 9.2.0. CI now keys its pip cache on both dependency declarations, checks installed dependency consistency, reports Tk/display information and includes captured geometry diagnostics in the JUnit artifact. The Flutter job is unchanged.

Local verification used a fresh Python 3.14.6 x64 environment under `build/ci78-venv/`. The original venv and release-build pins were preserved. No source, schema, Android, security policy, packaging or production data changes were made.

| Check | Actual result |
| --- | --- |
| Original two failing tests using the previous `.venv` | **2 passed**, unconstrained local desktop. |
| `build\ci78-venv\Scripts\python.exe -m pytest tests/test_app_callbacks.py::test_catalog_grid_reflows_fixed_width_cards_when_width_changes tests/test_app_callbacks.py::test_catalog_grid_renders_fixed_width_cards_left_aligned_at_responsive_sizes tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable -q -ra -s` | **5 passed**, including both explicit small-desktop cases. |
| `build\ci78-venv\Scripts\python.exe -m pytest tests/test_app_callbacks.py tests/test_catalog.py tests/test_intake_ui.py tests/test_status_colors.py -q -ra -o junit_logging=system-out --junitxml=build/ci78-focused.xml` | **194 passed, 2 skipped, 0 failed**. The two skips were Tcl/Tk initialization errors. Both native and small-desktop variants of the previously failed tests passed. |
| `build\ci78-venv\Scripts\python.exe -m pytest -q -ra -o junit_logging=system-out --junitxml=build/ci78-desktop.xml` | **687 passed, 19 skipped, 1 failed**. Both corrected geometry tests passed. The existing Fallback updater UI test timed out waiting for its mocked download to finish. The skips were 17 provider diagnostic checks and two Tcl/Tk initialization failures. |
| `build\ci78-venv\Scripts\python.exe -m pytest tests/test_updates.py::test_update_page_reports_verified_download_and_storage_location -q -ra` | **2 passed** (Portable and Fallback) on isolated retry. The updater timeout was not reproduced in this retry. |
| `build\ci78-venv\Scripts\python.exe -m pytest -q -ra -o junit_logging=system-out --junitxml=build/ci78-desktop-rerun.xml` | **685 passed, 19 skipped, 3 failed**. Both form cases retained their previous dimensions after the owner window was resized, despite the requested 960×700 size being within the reported limits. The existing mobile pairing test also failed its immediate connected-state assertion after HTTP 200. |
| `build\ci78-venv\Scripts\python.exe -m pytest tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable tests/test_app_callbacks.py::test_catalog_grid_renders_fixed_width_cards_left_aligned_at_responsive_sizes tests/test_mobile_connection.py::test_pairing_consumes_expiring_credential_and_authenticates_device -q -ra -s` after setting the owner size before mapping the form | **5 passed**. Both exact minimum form assertions and the isolated pairing test passed. |
| Focused regression command repeated with `--junitxml=build/ci78-focused-final.xml` | **184 passed, 2 skipped, 10 failed**. Two Tcl/Tk initialization skips were followed by eight existing shell tests failing with a stale ttkbootstrap root and two existing photo-preview tests missing their images. All four corrected geometry cases passed. |
| `build\ci78-venv\Scripts\python.exe -m pytest -q -ra -o junit_logging=system-out --junitxml=build/ci78-desktop-final.xml` | **688 passed, 19 skipped, 0 failed**. All four corrected geometry cases and the display-independent Catalog calculation test passed. Seventeen provider diagnostic checks and two other Tcl/Tk initialization cases were skipped. |
| Focused regression command with process-local `TCL_LIBRARY` and `TK_LIBRARY` pointing to copies of the installed runtime under `build/ci78-tcl/`, `--junitxml=build/ci78-focused-tcl.xml` | **182 passed, 1 skipped, 13 failed**. Copying the runtime did not eliminate the initialization/stale-root problem. Eleven existing shell cases failed the single-root guard and two existing photo-preview checks failed. The corrected geometry cases passed. No global runtime setting was changed. |
| `build\phase1-tools\actionlint.exe .github/workflows/ci.yml` and `build\ci78-venv\Scripts\python.exe -m pip check` | Passed. The Tk diagnostic command also ran successfully. |

The second full run reproduced the previously observed transient-window event-order problem locally. The final form harness sets the 400×300 owner size before displaying the transient, then checks the default, exact minimum and available larger dimensions. This avoids overlapping owner and child resize requests while keeping the small-owner, field-alignment, scroll and preview assertions. The unrelated update and pairing timing failures remain recorded and no tests or production behavior in those components were changed.

The final full suite with the ordinary local Tcl/Tk runtime passed, but the focused reruns show that this environment remains intermittently unreliable. Hosted verification of the corrected workflow is pending review and publication of the local correction.
## Catalog and Inventory visual refresh - local verification

Starting baseline: clean `main` at `288d526ba420c6e2509d71d5c010d41760c7211b`, matching `origin/main`. The Catalog now displays the cover, prominent title, secondary author, genre label, and `Copy X of Y`, with no card price. Inventory retains its native Treeview, all columns and actions, Copy IDs, and price values. No database, Android, pairing, packaging, business-logic, or release code was changed.

`CatalogService.list_copies()` calculates `display_copy_number` with `ROW_NUMBER()` and `display_copy_count` with `COUNT()` partitioned by authoritative `book_id` and ordered by stable local `copies.id`. The eligible-copy CTE excludes Trash and pending storage operations before the window calculation. Sold copies remain eligible. Search and filters apply afterward, so each returned row retains its position and denominator from the complete eligible record group. The display values do not replace the stored `copy_number`, local Copy ID, Copy Code, or permanent UUID.

Five complete desktop runs were attempted: **694 passed, 18 skipped, 1 failed**; **688 passed, 18 skipped, 7 failed**; **683 passed, 18 skipped, 12 failed**; **684 passed, 19 skipped, 12 failed**; and the latest pinned Windows CI dependency run had **684 passed, 19 skipped, 13 failed**. The first run failed only the existing mocked Fallback updater UI completion timeout; its Portable/Fallback variants passed in isolation (**2 passed**). In the latest run, eleven existing ttkbootstrap single-root cases failed and two existing Add/Edit photo-preview checks had empty Tk image handles. No Catalog, Inventory, copy-number, or genre-color test failed in any full run. The two photo-preview failures passed in an isolated retry (**2 passed**). Skips included provider UI checks where the local Tcl runtime could not load `ttk/sizegrip.tcl`, plus a startup-dependent geometry case. Python emitted existing Tk/ttkbootstrap deprecation and unraisable Tk-variable warnings. Full-suite acceptance is not clean in this local runtime and remains pending a stable run.

The final focused Catalog/Inventory command selected the copy-number lifecycle and filter tests, Catalog grid and card tests, Inventory row/tree/toolbar checks, sorting, and theme-style mapping from `test_catalog.py`, `test_app_callbacks.py`, `test_genre_colors.py`, and `test_status_colors.py`: **16 passed, 158 deselected**. The complete `tests/test_catalog.py` service suite also passed: **77 passed**. It covered same-title separate records, one and multiple copies, sold copies, search/status filtering, Trash and restoration, pending storage operations, long card text, custom genre colors, no visible Catalog price, and the retained Inventory fields and horizontal scrollbar. The genre color tests verified repeatability, distinct sample colors, and WCAG AA text contrast for Clam, Flatly, Light, and Dark.

Native inspection of both application pages under all four themes, screenshot capture, and physical Windows DPI scaling were not completed. The supplied mockup images were not available in this workspace, and the native computer-use channel was unavailable. Tk widget and simulated geometry assertions are not substitutes for that acceptance. No Android hardware or frozen-package verification was required or run.

## Inventory geometry and Tk test isolation

The [hosted Windows job](https://github.com/hectordoesgorug/BookLedger/actions/runs/51830506114/job/160237990887) at `307d499` reported 697 passed, 17 skipped and 2 failed. Both Inventory tests stopped before widget construction. On the 1024×768 runner (Python 3.14.11, Tk 9.0.5), the initial maximum was 1024×720 and the mapped diagnostic maximum was 1008×681. The fixture calculated 960×700 too early. The window manager delivered 960×681.

The fixture now processes pending events and requires a mapped window before reading the minimum and maximum. It still checks the exact target and waits at most two seconds for a Configure signal. It avoids waiting again if the signal or timeout already fired. Both Inventory tests also set a 1008×681 maximum on Map in a separate case. The scrollbar check covers its lower edge and scrolling to the right end. Production dimensions and the form's exact 960×700 minimum assertion are unchanged.

Local PowerShell commands from the repository root used Python 3.14.6, Tcl/Tk 8.6.15, ttkbootstrap 2.2.3 and a 1920×1080 screen at Tk scaling 1.333. A fresh root reported a maximum of 1920×1080 before mapping and 1924×1061 afterward.

| Command | Result |
| --- | --- |
| `build/ci78-venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py -k "sidebar_footer or edit_form_uses_the_same or photo_preview_and_manual" -q -rs --tb=line` | Before cleanup, 13 passed, 2 skipped, 0 failed, 108 deselected. Two shell cases could not load Tcl/Tk scripts. |
| `build/ci78-venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "inventory_tree_keeps or inventory_filter_toolbar" -q -s --tb=line` | With the new cases and original fixture, 2 passed and both mapped cases failed at 960×681 against 960×700. After correction, 4 passed, 0 skipped, 0 failed, 90 deselected. Both layouts executed at exactly 960×700 and 960×681. |
| `build/ci78-venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py -k "catalog or inventory or sidebar_footer or form_minimum or edit_form or photo" -q -ra --tb=line` | 37 passed, 1 skipped, 0 failed, 87 deselected. One shell case lacked `tcl_findLibrary`. |
| `build/ci78-venv/Scripts/python.exe -m pytest -q -ra -o junit_logging=system-out --junitxml=build/phase2-stabilization.xml` | 698 passed, 19 skipped, 1 failed. The mocked Fallback download still had a pending cancellation handle after two seconds. |
| `build/ci78-venv/Scripts/python.exe -m pytest tests/test_updates.py::test_update_page_reports_verified_download_and_storage_location -q -ra` | Both variants passed in isolation. |
| `.venv/Scripts/python.exe -m pytest -q -ra -o junit_logging=system-out --junitxml=build/phase2-stabilization-dev.xml` | 699 passed, 19 skipped, 0 failed with ttkbootstrap 2.2.10. |
| `build/ci78-venv/Scripts/python.exe -m compileall -q src tests`, `build/ci78-venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml`, `.venv/Scripts/python.exe -m pip check`, `git diff --check` | Passed. |

Both full runs passed all four Inventory cases, both Catalog grid and form size variants and both preview checks. Each skipped 17 provider checks for the fixture’s missing `ttk/sizegrip.tcl` path and two sidebar cases during Tcl/Tk startup. The updater timeout remains intermittent and outside this change.

The earlier eleven single-root failures and two empty previews did not recur together in the baseline selection. In a separate Python probe, raising `tk.TclError` immediately after the real `Style.__init__` left the default root alive. The next ttkbootstrap window rejected a second root, and a Pillow PhotoImage created without an explicit master belonged to the wrong interpreter. A label on a fresh Tk root rejected that image. The sidebar test now destroys only a newly registered bootstrap root on failed construction. Repeating the injection through the corrected test confirmed that the root and Style singleton cleared, the next shell test passed and a fresh label accepted its image. This demonstrates a test isolation failure path. The original intermittent Tcl file loading errors remain unexplained.

The constrained cases simulate a change in client limits on Windows. Hosted Tk 9 verification of this correction remains pending.

## v2.0.0 development - Dashboard, Catalog and Inventory refinement

### Local Windows checks

Commands ran in PowerShell from the repository root. The table uses `$python = "build/ci78-venv/Scripts/python.exe"`. Counts are per invocation.

| Command | Result |
| --- | --- |
| `& $python -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py tests/test_status_colors.py tests/test_genre_colors.py tests/test_catalog_card_text.py tests/test_catalog.py -q -ra --tb=line` | During refinement, 212 passed, 2 sidebar startup skips, 0 failed. |
| `& $python -m pytest tests/test_app_callbacks.py -k "dashboard or configure_style or catalog_card_shows" -q --tb=short` | 5 passed, 1 skipped, 0 failed, 89 deselected. |
| `& $python -m pytest tests/test_app_callbacks.py -k dashboard -q -rs --tb=short` | 1 passed, 94 deselected. |
| `& $python -m pytest -q -ra --tb=line --junitxml=build/phase2b.xml` | 699 passed, 19 skipped, 1 failed. Windows aborted the connection in `test_unknown_endpoints_do_not_expose_transfer` (10053). Native capture overlapped this run. |
| `& $python -m pytest tests/test_mobile_connection.py::test_unknown_endpoints_do_not_expose_transfer -q --tb=short` | 1 passed in isolation. |
| `& $python -m pytest -q -ra --tb=line --junitxml=build/phase2b-solo.xml` | With capture closed, 701 passed, 18 skipped, 0 failed. |
| `& $python -m compileall -q src tests`, `& $python -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml`, `git diff --check` | Passed. |

Both full runs skipped 17 provider tests because the fixture could not find `ttk/sizegrip.tcl`. Tcl/Tk startup also skipped two sidebar cases in the first run and one Clam case in the second. The constrained Inventory, Catalog and form checks ran. The socket abort remains unexplained. No mobile code or geometry fixture changed.

### Native appearance

On Windows with Python 3.14.6, Tk 8.6 and ttkbootstrap 2.2.3, a local disposable harness captured Dashboard, Inventory and Catalog before and after at 1280x830 and 1000x650. It switched between Clam, Flatly, Light and Dark through Settings in one session and checked the stored preference each time. Eight synthetic copies covered duplicate books, long text and all four statuses.

The Catalog showed three columns at the larger size and two at the smaller size. Cards were 250 pixels wide with compact badges and readable copy details. Empty and single-result captures confirmed Dark workspace continuity. Inventory retained its horizontal scrollbar and visible selection. The six Dashboard values and four quick actions fit both captures. The local gallery contains 56 images, including eight additional filtered views.

The display reported 96 DPI. Simulated Tk scaling and client limits do not establish physical high-DPI behavior. Higher Windows scaling, hosted CI and owner visual approval remain pending.

## v2.0.0 development - Portrait Catalog previews

### Local desktop tests

| PowerShell command from the repository root | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py tests/test_catalog_card_text.py tests/test_catalog.py tests/test_genre_colors.py tests/test_status_colors.py -q -ra --tb=short --junitxml=build/focused82.xml` | 193 passed, 2 skipped, 0 failed. Tk startup skipped the About footer and one Catalog grid case. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/catalog82.xml` | 713 passed, 17 skipped, 0 failed. Both previously skipped cases passed. All skips were provider diagnostics requiring `ttk/sizegrip.tcl`. |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `git diff --check` | Passed. |

The initial focused run had 189 passes, 2 skips and 3 failures. Both new 620-pixel window cases exposed a hidden scrollbar. Packing the scrollbar before the canvas fixed the layout. Pillow rounded a narrow test image to 41 pixels wide at 249 pixels high, so the test now checks that exact size. A native edge check also caught a one-pixel vertical shift for full-height covers. Positioning by half the remaining space kept all edges inside the preview.

### Windows Catalog measurements

The same 16 disposable records were used before and after. At 96 DPI the old 250 by 347 pixel cards had a measured 228 by 180 preview because the frame expanded horizontally. The revised cards measured 190 by 417 with a 166 by 249 preview, 12-pixel gaps and equal heights across the grid. Height depends on the longest displayed content.

| Client area | Clam canvas width | Flatly, Light and Dark canvas width | Columns before | Columns after |
| --- | ---: | ---: | ---: | ---: |
| 1000 by 650 | 739 | 746 | 2 | 3 |
| 1280 by 830 | 1019 | 1026 | 3 | 5 |
| 1920 by 1009 maximized | 1659 | 1666 | 6 | 8 |

The 32 local comparison captures include all four themes and the bottom of the maximized grid. Checks covered portrait, landscape, square, narrow and missing photos, sold and locked copies, duplicate records, long text and Copy IDs. The harness checked image bounds and centering, uniform card heights and horizontal containment. Automated tests exercised scaled dimensions and simulated Tk scaling. Physical Windows scaling above 96 DPI, hosted CI and owner acceptance remain unverified.

## Catalog text height on constrained Windows desktops

The original test stacked two 410-pixel cards in a frame without scrolling. With only `root.maxsize(1008, 681)` and geometry logging added, the frame requested 820 pixels. Tk allocated 410 pixels to the first card and 271 to the second. The second title and author containers each received 1 pixel for labels requiring 38 and 34 pixels respectively. This reproduced the hosted title failure locally.

The test now uses the existing resize fixture and places the cards side by side at 1008 by 681. It removes the old frame caption, intervening copy label and price. It checks actual card and text-block heights alongside requested sizes, ellipses and sufficient space for each label. The separate rendering test uses the production grid and checks both long fields at simulated 96 and 144 DPI. No production code or shared geometry fixture changed.

### Local verification

PowerShell commands ran from the repository root with Python 3.14.6, Tk 8.6 and ttkbootstrap 2.2.10. The physical display was 1920 by 1080. Only the client area was constrained.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py::test_catalog_cards_keep_equal_text_and_overall_heights_for_long_values -q -s -rs --tb=short` | 1 failed with the original vertical layout and temporary cap. After correction, 1 passed at exactly 1008 by 681. |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "catalog_grid or catalog_card or catalog_dimensions or catalog_thumbnail" -q -s -rs --tb=short` | 19 passed, 0 failed, 0 skipped, 87 deselected. Both responsive grid variants ran. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/catalog82a.xml` | 712 passed, 0 failed, 18 skipped. All Catalog cases ran. Seventeen provider cases lacked `ttk/sizegrip.tcl` and one Dark sidebar case could not load `init.tcl`. |
| `.venv/Scripts/python.exe -m pytest "tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-dark]" -q -rs` | 1 passed in isolation. |
| `.venv/Scripts/python.exe build/review82a.py` | Local disposable harness, outside version control. The running Catalog passed in Clam, Flatly, Light and Dark. |
| `.venv/Scripts/python.exe -m compileall -q src tests` and `git diff --check` | Passed. |

In all four themes the running Catalog displayed five disposable copies in three columns at 1008 by 681. Each card measured 190 by 417 pixels. Long titles and authors wrapped to two lines with ellipses and fit their respective 46- and 38-pixel containers. Scrolling reached the last row. The failure was confined to the synthetic layout. Hosted verification remains pending.

## Catalog typography, photo fitting and rounded controls

[Hosted CI run 7](https://github.com/hectordoesgorug/BookLedger/actions/runs/51871059099) passed on the starting commit `b632de0`. The following checks apply to the local working tree. No hosted run was triggered for these changes.

### Windows desktop tests

PowerShell commands ran from the repository root. The development environment used Python 3.14.6, Tk 8.6 and ttkbootstrap 2.2.10. The additional pinned selection used ttkbootstrap 2.2.3.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py tests/test_intake_ui.py tests/test_catalog_card_text.py tests/test_catalog.py tests/test_genre_colors.py tests/test_status_colors.py -q -ra --tb=short --junitxml=build/focused83.xml` | 225 passed, 0 failed, 2 sidebar startup skips. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop83.xml` | 712 passed, 0 failed, 19 skipped. The provider fixture lacked `ttk/sizegrip.tcl` for 17 cases. Tcl/Tk startup skipped the Flatly sidebar and Dashboard cases. |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "dashboard or (sidebar_footer and flatly and 960x700)" -q -rs` | Both cases passed in isolation. |
| `build/ci78-venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "catalog_card or catalog_thumbnail or catalog_grid or dashboard or rounded or inventory_filter or configure_style" -q --tb=short -rs` | 23 passed, 0 failed, 0 skipped. |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed. |

An initial Inventory callback test omitted the first population of the table from its expected sequence. The corrected assertion covers that call as well as Add, Edit, filter selection and Clear. The thumbnail checks use a centered circle and edge markers to detect off-center crops or distortion, compare stored bytes before and after rendering and verify sold-image processing. The constrained text-height and responsive grid cases ran in the full suite.

### Native review

The local disposable harness ran as `.venv/Scripts/python.exe build/review83.py before` and `.venv/Scripts/python.exe build/review83.py after`. It used the starting commit's application module for the comparison and 16 synthetic records in each run. The review files are outside version control.

- Dashboard, Catalog, Inventory and Acquisitions were captured at 1280 by 830 and 1000 by 700 in Clam, Flatly, Light and Dark. The gallery contains 40 matching pairs, including scrolled views, plus four Inventory state captures.
- At 96 DPI, the grid retained five and three columns respectively. Cards measured 190 by 407 pixels with this sample, down from 190 by 417. The centered crop filled the 166 by 249 preview. Missing-photo text, SOLD indicators, locks and long text remained visible.
- Nominal corner radii were 10 pixels for statistics and intake panels, 8 for Catalog cards and 6 for buttons and filter controls. The initial single-pixel tile center was slow to paint. The final styles reuse wider tiles per theme and scale. The Tk image list stayed unchanged during scrolling.
- The review exercised active-session theme changes, checked saved preferences and inspected focus, active, pressed, disabled and selected states. The Down key opened the native combobox list in every theme.
- Physical Windows scaling above 96 DPI remains unverified. Simulated Tk scaling covered the Catalog geometry at 96 and 144 DPI. Owner visual acceptance and hosted verification of the local changes remain pending.

## Dashboard gallery and acquisition summary

[CI run 8](https://github.com/hectordoesgorug/BookLedger/actions/runs/51873416425) passed for the starting commit `33edf05`. Verification of the Dashboard changes was local.

### Windows desktop regression checks

Commands ran in PowerShell from the repository root.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest tests/test_catalog.py tests/test_app_callbacks.py -k "dashboard or catalog_card or catalog_grid or configure_style or rounded" -q -ra --tb=short --junitxml=build/focused84.xml` | 14 passed, 1 skipped, 0 failed, 171 deselected. The simulated 144 DPI Catalog case could not start Tcl and passed in the full run. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop84.xml` | 715 passed, 18 skipped, 0 failed. The provider fixture lacked `ttk/sizegrip.tcl` for 17 tests. One Clam sidebar case skipped during Tcl startup. |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "sidebar_footer and clam and 1000x650" -q -rs` | The skipped Clam sidebar case passed in isolation. |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed. |

The data tests cover empty and single-copy libraries, the five-copy limit, tied timestamps, sold copies, numbering across the full eligible collection, Trash, restoration, pending entries and local year, month and leap-day boundaries. The widget test exercises all four themes, measured reflow in a virtual workspace, unchanged counters, all quick actions, price-free cards, missing photos, double-click identity and refresh to an empty gallery. The existing constrained Catalog tests ran in the full suite.

### Native Dashboard review

The local harness ran as `.venv/Scripts/python.exe build/review84.py before` and `.venv/Scripts/python.exe build/review84.py after`. It used separate disposable profiles with the same 16 synthetic copies. An early capture exposed a first-layout problem when the resize event had already fired. The Dashboard now lays out each section immediately as well as on subsequent resizes.

| Windows client size at 96 DPI | Counters | Recent copies |
| --- | --- | --- |
| 1280 by 830 | Six across | Five across |
| 1000 by 650 | Two rows of three | Three above two |
| 1920 by 1009 maximized | Six across | Five across |

Clam, Flatly, Light and Dark followed the same arrangement. The acquisition summary was reachable by scrolling the single Dashboard viewport at the constrained size. Double-clicking the third photo opened Details for BL-000014. After a third copy of an existing title was added, the save callback refreshed the first card to BL-000017 with Copy 3 of 3.

The local gallery includes 12 matched before-and-after pairs, four scrolled views and one refresh capture. The harness and screenshots stay outside version control. Physical Windows scaling above 96 DPI, hosted CI for these edits and owner acceptance remain open.

## Main pages — Phase 3A

Local Windows verification used the repository root and baseline `10de71f`. The six pages retain the native controls and callbacks. Reports and Update share the Dashboard's measured row layout. Settings uses scrollable forms and keeps the poster canvas and palette in their own workspace.

| PowerShell command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q --tb=short --junitxml=build/focused85.xml tests/test_app_callbacks.py tests/test_reports.py tests/test_status_colors.py tests/test_updates.py tests/test_provider_diagnostic.py tests/test_settings_management.py tests/test_config_store.py tests/test_currency.py tests/test_scrolling.py tests/test_main_pages.py` | 227 passed, 19 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop85.xml` | 715 passed, 19 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "sidebar_footer and 1000x650" -q -rs` | 3 passed, 1 skipped, 0 failed, 103 deselected. Light skipped during Tcl startup. |
| `.venv/Scripts/python.exe -m pytest tests/test_app_callbacks.py -k "sidebar_footer and clam and 960x700" -q -rs` | 1 passed, 0 skipped, 0 failed, 106 deselected |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

Both suites skipped 17 provider diagnostic cases because the fixture could not find `ttk/sizegrip.tcl`. The other skips were intermittent Tcl/Tk startup failures. The focused suite skipped the Clam and Flatly 1000 by 650 sidebar cases. The full suite skipped Flatly at 1000 by 650 and Clam at 960 by 700. Each passed separately. The counts above keep the original skips.

Early runs exposed two Update tests tied to the previous widget hierarchy and style names. The revised tests still check all five actions in order and exact release-note colors. A simulated 144 DPI Catalog test left Tk scaling changed for subsequent tests. It now restores the original value. The full application test runs once in its own process because ttkbootstrap reused a style from a destroyed interpreter during the initial full run. It exercises all six pages at a requested 1008 by 681 across all four themes, including tab access, focus scrolling, chart bounds, long genre labels, sale columns and scrollbars, guide colors and Update action wrapping.

### Native review

The local harness ran as `.venv/Scripts/python.exe -X utf8 build/review85.py before` and `.venv/Scripts/python.exe -X utf8 build/review85.py after`. It used disposable libraries with 16 sample copies, synthetic sale and revenue rows, a simulated paired service and an offline update response. No actual sale, production library change, download, destructive action or installation was needed.

The gallery contains 132 matched pairs across Clam, Flatly, Light and Dark at 96 DPI. Each theme includes 1280 by 830, 1000 by 650 and maximized 1920 by 1009 views of all six pages, including all six Settings tabs. Twelve additional captures show the lower portions of Reports, Metadata Sources and Preferences at the smallest size. The review caught a voided-sale line crossing the scrollbar and low-contrast Settings text in Dark. The final captures show the corrected table and theme colors.

An additional Dark check with simulated Tk scaling near 144 DPI at 1000 by 650 showed horizontal scrolling for wide settings sections. Physical Windows scaling above 96 DPI, hosted CI for this diff, owner acceptance and release verification including Issue #22 remain open. The local review files are excluded from version control.

## Desktop navigation and page refinements

Local Windows checks used the repository root at baseline `1cf70d1` with the working changes applied.

| PowerShell command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focused86.xml tests/test_app_callbacks.py tests/test_main_pages.py tests/test_mobile_connection.py tests/test_settings_management.py tests/test_updates.py tests/test_status_colors.py tests/test_scrolling.py` | 183 passed, 2 skipped, 1 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra -o faulthandler_timeout=45 --tb=short --junitxml=build/focused86b.xml tests/test_mobile_connection.py tests/test_app_callbacks.py tests/test_main_pages.py tests/test_settings_management.py tests/test_updates.py tests/test_status_colors.py tests/test_scrolling.py` | 184 passed, 2 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop86.xml` | 716 passed, 18 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs tests/test_mobile_connection.py 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 18 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The first focused run timed out waiting for a localhost HTTP response in `test_pairing_validates_content_and_payload[payload3-400]`. The case passed with the mobile suite first, in the full suite and in the separate check. The cause remains uncertain. No service behavior, timeout or expected response changed.

Each focused run skipped two sidebar cases during Tcl/Tk startup. The full run skipped 17 provider diagnostics because the fixture could not find `ttk/sizegrip.tcl` and one Clam sidebar case during Tcl initialization. The Clam case passed separately. The new assertions exercise sidebar keyboard activation, page changes and workspace width, mapped size limits, native popup colors and Escape, pairing states and callbacks, all ten guide pages and release-note expansion. The taller Update test uses a virtual widget allocation. The constrained startup test sets a mapped window limit.

### Windows visual review

The local harness ran as `.venv/Scripts/python.exe -X utf8 build/review86.py before` and `.venv/Scripts/python.exe -X utf8 build/review86.py after`. Separate disposable profiles used synthetic books, a simulated pairing service and an offline update response. The pairing instructions were checked against `mobile/lib/main.dart` and `mobile/lib/connection/mobile_setup_screen.dart`.

At 96 DPI the window opened at 1280 by 850 with a 1000 by 650 minimum. Clam, Flatly, Light and Dark showed the complete Dashboard at the default size and retained scrolling at the minimum. Collapsing the sidebar recovered 146 pixels. The pairing cards kept equal heights through code expiry. At the default size they measured 404 pixels in Clam and 400 pixels in the other themes. The release-note area grew from 138 pixels to 528 at the default size and 289 at the minimum. Open Catalog and Inventory lists used dark surfaces and teal selection in Dark.

The local gallery includes 60 matched pairs and 16 extra views of the compact sidebar and setup instructions. The review harness and screenshots remain outside version control. Physical higher-DPI displays, live device pairing, packaged updates, hosted CI for this diff and owner acceptance remain unverified.

## Desktop setup, About and global search

Local Windows checks ran from the repository root with the working changes over `b17026c`.

| PowerShell command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focused86a.xml tests/test_main_pages.py tests/test_app_callbacks.py tests/test_catalog.py tests/test_resources.py tests/test_status_colors.py` | 202 passed, 2 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop86a.xml` | 714 passed, 19 skipped, 1 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs tests/test_mobile_connection.py 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]' 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]' 'tests/test_app_callbacks.py::test_catalog_grid_renders_fixed_width_cards_left_aligned_at_responsive_sizes[native-limits]'` | 19 passed, 1 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop86a-check.xml` | 715 passed, 19 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-dark]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The first desktop run failed at tests/test_mobile_connection.py line 234. The connection handler writes HTTP 200 before recording the confirmation, so the immediate assertion can race the server. The mobile suite and second full run passed that case without changes to pairing or tests.

Both desktop runs skipped 17 provider diagnostics. The fixture looks under Tcl’s `info library` directory for `ttk/sizegrip.tcl`. The file exists under the separate Tk library here. Tcl/Tk startup also skipped the Clam and Flatly sidebar cases in the focused run, Flatly and the native Catalog grid in the first desktop run, and Flatly and Dark sidebar cases in the second. The combined mobile and geometry check passed Clam and the grid but skipped Flatly. Flatly and Dark each passed alone.

The four-theme application test checked the five aligned icons, pairing card geometry, security disclosures, teal headings, four shortcuts, all ten guide pages and Back/Next. Mouse and keyboard activation sent the expected license and notices URLs to a mocked browser. Ctrl+F, clicking the hint, Enter, clearing, changing pages and switching themes kept the hint separate from the query. Catalog already matches permanent IDs through `c.copy_code LIKE ?`.

The local capture harness ran with `.venv/Scripts/python.exe -X utf8 build/review86a.py before` and `.venv/Scripts/python.exe -X utf8 build/review86a.py after` using disposable books and simulated pairing. At 96 DPI the 32 pairs cover Mobile App Setup, About, guide page 5 and a Copy ID search at 1280 by 850 and 1000 by 650 in Light, Dark, Clam and Flatly. The four shortcuts fit on one row at both sizes. The harness and gallery remain outside version control. Higher physical DPI, live phone pairing, browser launch, hosted CI and owner acceptance remain unverified.

## Reports workspace and inventory breakdowns

Local Windows checks ran from the repository root with working changes over `2b33631`.

| PowerShell command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q tests/test_reports.py --tb=short` | 15 passed, 0 skipped, 0 failed |
| `$env:BOOKLEDGER_PAGE_TEST_CHILD='1'; .venv/Scripts/python.exe -m pytest -q --tb=short tests/test_reports.py tests/test_main_pages.py` | 16 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop87.xml` | 716 passed, 19 skipped, 0 failed before the keyboard fix |
| `.venv/Scripts/python.exe -m pytest -q -rs tests/test_app_callbacks.py::test_dashboard_metrics_actions_and_recent_gallery` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-dark]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop87final.xml` | 716 passed, 19 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The focused run used the page test's direct child mode. The full run used normal process isolation. An intermediate edit misplaced a geometry assertion and caused a collection error. Moving it into the Reports helper restored collection. The first desktop run skipped 17 provider diagnostics because the fixture checks the Tcl library for `ttk/sizegrip.tcl`. The Dashboard and Dark sidebar tests skipped during Tk initialization and passed separately. The final desktop run skipped the same 17 provider diagnostics and two sidebar tests during Tcl/Tk startup. The Clam and Flatly sidebar cases each passed in a separate process.

A disposable SQLite library verified physical-copy counts against Inventory Summary, including multiple copies of one title, Sold copies, custom values, Not Specified locations, Trash, restoration and pending operations. The tests also checked tie ordering, empty reports, daily sales, voided sales and valuation. The application test used controlled chart data to check month retention, long labels, end-of-list scrolling, sidebar resizing, theme changes and one query per breakdown during a page visit.

### Reports on Windows

The local harness ran with `.venv/Scripts/python.exe -X utf8 build/review87.py views`. It used 16 disposable copies across 15 titles and nine historical sales. The first harness attempt accessed the theme control before opening Settings. The corrected harness initialized Settings first. The final run captured all five views in Clam, Flatly, Light and Dark at 96 DPI. The 1000 by 650 captures show the page scrolled to the chart. In Light and Dark each chart measured 568 pixels wide at that size, 848 at 1280 by 850, 994 with the sidebar collapsed at 1280 by 850, and 1488 maximized at 1920 by 1009.

`.venv/Scripts/python.exe -X utf8 build/gallery87.py` checked all 80 PNG files, their dimensions and the review ZIP. The captures preceded a keyboard-only fix. In the disposable app, Tab moved focus but Space failed to select Genre. The runtime TButton bindings lacked Space. After binding Space and Return on the five report buttons, `.venv/Scripts/python.exe -X utf8 build/keyboard87.py keyboard` passed simulated Tab and Space activation across the four breakdowns and retained the view and historical month after a theme change through Settings. The page regression also exercises Return. The harnesses and captures remain outside version control. Physical higher DPI, hosted CI on these changes and owner acceptance remain unverified.

## Desktop forms and dialogs

Local Windows checks ran from the repository root with working changes over `918fa7d`.

| PowerShell command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short tests/test_intake_ui.py` | 31 passed before adding the dialog choice test |
| `$env:BOOKLEDGER_PAGE_TEST_CHILD='1'; .venv/Scripts/python.exe -m pytest -q --tb=short tests/test_main_pages.py` | 1 passed in direct child mode |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focused88.xml tests/test_intake_ui.py tests/test_main_pages.py tests/test_app_callbacks.py tests/test_catalog.py tests/test_metadata.py tests/test_mobile_incoming.py tests/test_currency.py tests/test_description_shortener.py tests/test_settings_management.py tests/test_status_colors.py` | 335 passed, 2 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop88.xml` | 717 passed, 19 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs tests/test_intake_ui.py::test_edit_form_uses_the_same_two_column_layout` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -rs 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-light]'` | 1 passed, 0 skipped, 0 failed |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The focused suite skipped the Edit Book layout and Clam sidebar tests during Tcl/Tk startup. The full suite skipped the Flatly and Light sidebar tests at initialization and 17 provider diagnostics because the fixture checks the Tcl library for `ttk/sizegrip.tcl`. The four distinct startup skips passed in separate processes. The provider diagnostics remain unverified.

The tests cover manual and ISBN intake, preservation of manual metadata, mobile callbacks, cancellation, complete portrait and landscape previews and the locked Sold price. The dialog tests exercise duplicate selection, separate records, original and shortened descriptions, cancellation and sale reversal without committing a sale. The application test posts real dropdowns, dismisses them with Escape, checks focus scrolling and verifies that the read-only text includes the price, physical-copy identifiers, synopsis and sale history. The currency dialog uses identical currencies to exercise feedback without requesting a rate.

### Windows visual review of forms

The local harness ran as `.venv/Scripts/python.exe -X utf8 build/review88.py before` and `.venv/Scripts/python.exe -X utf8 build/review88.py after` with a disposable library, simulated provider responses and a synthetic Sold copy. The gallery check (`.venv/Scripts/python.exe -X utf8 build/gallery88.py`) compared 44 screenshot pairs and checked the ZIP. Clam, Flatly, Light and Dark each include Add, Edit, minimum-size validation and locked-price states, two Details records, duplicate selection, description comparison, sale reversal, currency conversion and API help. Native captures used 96 DPI. The form kept its 960 by 700 minimum and the preview retained the entire photograph.

`.venv/Scripts/python.exe -X utf8 build/dpi88.py dpi` exercised the 960 by 700 Add form in Dark at Tk scaling factors of 1.33, 1.67 and 2.0. The harness reported no child outside the form width. Changing Tk scaling after startup can reuse cached fonts and does not verify physical Windows high DPI. The harnesses and review images remain outside version control. Live providers, hardware capture, physical higher DPI, hosted CI on this diff and owner acceptance remain unverified.

## Compact book forms and physical-copy menus

Windows PowerShell from the repository root, using disposable records. The tests check panel membership, validation rows, action icons and callbacks, disabled Refresh, scroll reachability at 960 by 700, preview dimensions and missing files. Menu checks cover copy targeting, command order, current status and Tk colors. The four-theme application test now focuses each combobox and processes pending layout events before posting its dropdown. The assertions still require a visible list, matching colors, Escape dismissal and an unchanged value.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q --tb=short tests/test_intake_ui.py -k "photo_preview_and_manual or sold_copy_price"` | Development runs had two failures from calling a Pillow height property, then one failure and one skip while correcting the four-pixel preview inset. The next run had one pass and one skip. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short tests/test_intake_ui.py tests/test_app_callbacks.py -k "form or photo_preview or context_menu"` | 17 passed, 1 skipped, 121 deselected |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable` | 1 passed, 1 skipped |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focused88a.xml tests/test_intake_ui.py tests/test_main_pages.py tests/test_app_callbacks.py tests/test_resources.py` | 152 passed, 2 skipped, 1 failed at a filter dropdown |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short tests/test_intake_ui.py::test_form_minimum_size_keeps_scrollable_content_reachable[small-desktop]` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q --tb=short tests/test_main_pages.py` | 1 failed at the form dropdown before the focus change |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop88a.xml` | 719 passed, 18 skipped, 0 failed |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focusedfinal88a.xml tests/test_intake_ui.py tests/test_main_pages.py tests/test_app_callbacks.py tests/test_resources.py` | 151 passed, 3 skipped, 1 failed at Mobile App Setup |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-dark]'` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-light]'` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short tests/test_intake_ui.py::test_action_buttons_keep_callbacks_and_disabled_refresh` | 1 passed |
| `$env:BOOKLEDGER_PAGE_TEST_CHILD='1'; .venv/Scripts/python.exe -m pytest -q --tb=short tests/test_main_pages.py` | 1 passed in isolation |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The first focused run skipped the small-desktop form and Clam sidebar cases during Tk startup. Both passed in fresh processes. The full run skipped the Dark sidebar at Tk startup and 17 provider diagnostics because the fixture could not find `ttk/sizegrip.tcl` under the Tcl library. The later focused run skipped the action callbacks and Clam and Light sidebar cases during Tk startup. All four distinct sidebar or callback cases passed individually. The Mobile App Setup icon had an image but was unmapped during the later focused run. The same test passed in the full suite and in isolation. The intermittent mapping failure remains unexplained. Separate results do not change suite totals.

### Windows screenshot comparisons

The local harness used a disposable library, simulated service responses and synthetic covers. `.venv/Scripts/python.exe -X utf8 build/review88a.py before` and `.venv/Scripts/python.exe -X utf8 build/review88a.py after` captured 30 pairs at 96 DPI. `.venv/Scripts/python.exe -X utf8 build/gallery88a.py` checked the image pairs and ZIP integrity. The harnesses and screenshots are local review artifacts outside version control.

- Clam, Flatly, Light and Dark each showed Add and Edit opening at 1120 by 700, down from 1120 by 882. Validation was exercised at 960 by 700. Portrait, tall and landscape previews at 1120 by 880 retained the complete image with Metadata Status below it.
- Dashboard, Catalog and Inventory captures show the open native menu in Light and Dark. Windows retained a light border and embossed disabled text in Dark. Active colors were checked through Tk options. Native hover rendering remains unverified.
- `.venv/Scripts/python.exe -X utf8 build/dpi88a.py dpi` found no horizontal overflow at 960 by 700 in Dark at Tk scaling 1.33, 1.67 and 2.0. Changing Tk scaling after startup can reuse cached fonts. Physical high DPI, hosted CI for these edits and owner acceptance remain outstanding.

## Compact intake, Dashboard additions, Poster Setup and ISBN diagnostics

Windows PowerShell from the repository root. The Dashboard tests cover local midnight, Sunday to Monday, leap day, a week spanning two months, duplicate copies, Sold copies, Trash, restoration and pending storage. They check four columns and two rows of two at different workspace widths. Form tests measure the initial 960 by 700 client size, validation, scrolling, proportional previews and enlargement.

The constrained application test exercises all four themes. It moves and resizes a poster element using canvas events. In both diagnostic views it checks empty ISBN validation, busy controls, a simulated partial response, semantic colors, a slow fetch and clearing. The minimum-size dialog also scrolls to Close with a long message.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short tests/test_intake_ui.py tests/test_app_callbacks.py tests/test_catalog.py -k "form or dashboard or photo_preview"` | 21 passed, 1 skipped, 197 deselected |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short tests/test_app_callbacks.py::test_dashboard_metrics_actions_and_recent_gallery` | 1 passed separately after the Dashboard startup skip |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/focused89.xml tests/test_main_pages.py tests/test_catalog.py tests/test_intake_ui.py tests/test_posters.py tests/test_poster_status_transitions.py tests/test_provider_diagnostic.py tests/test_app_callbacks.py::test_dashboard_metrics_actions_and_recent_gallery` | 157 passed, 18 skipped, 1 failed. Focus restoration after closing the new test dialog moved the Settings scroll position. |
| `$env:BOOKLEDGER_PAGE_TEST_CHILD='1'; .venv/Scripts/python.exe -m pytest -q --tb=short tests/test_main_pages.py` | 1 passed after processing pending events after dialog teardown, with the original scroll assertions intact |
| `.venv/Scripts/python.exe -m pytest -q --tb=short tests/test_app_callbacks.py::test_configure_style_uses_the_matching_ttk_configure_call` | 4 failed before adding the poster spinbox to the expected style map, then 4 passed with additional color assertions |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktop89.xml` | 714 passed, 19 skipped, 4 failed at the style map |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/desktopfinal89.xml` | 719 passed, 18 skipped, 0 failed, 25 warnings |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` | 1 passed |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-bootstrap-light]'` | 1 passed |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

The focused run and both full runs each skipped 17 provider diagnostic cases because the existing fixture checks the Tcl library directory for `ttk/sizegrip.tcl`. These remain unverified. The other skips were Tk startup failures affecting Dashboard in the focused run, the Flatly and Light sidebar cases in the first full run and the Clam sidebar case in the final run. Each passed separately. The four-theme application test passed in both full runs.

### Windows visual and export checks

Local harness commands used disposable data and simulated responses. The harnesses, screenshots and comparison archive are outside version control.

- `.venv/Scripts/python.exe -X utf8 build/review89.py before` and `.venv/Scripts/python.exe -X utf8 build/review89.py after` captured Add, Edit, Dashboard, Poster Setup at two widths, Metadata Sources and the standalone ISBN test in Clam, Flatly, Light and Dark. Native captures used 96 DPI. The form client width changed from 1120 to 960 at height 700. The main window enforced its 1000-pixel minimum during the compact poster check.
- `.venv/Scripts/python.exe -X utf8 build/gallery89.py` verified 28 changed image pairs and ZIP integrity. The same 600 by 750 background, title, photograph and price produced byte-identical 1080 by 1350 PNG exports. The initial harness hit the long-title safeguard and supplied a shortened title for both exports.
- `.venv/Scripts/python.exe -X utf8 build/dpi89.py dpi` checked the Dark Add form with validation at Tk scaling 1.33, 1.67 and 2.0. No horizontal overflow was reported. Scaling an existing Tk process may reuse cached fonts. Physical high DPI, live provider responses, hosted CI for these changes and owner acceptance remain unverified.


## Desktop appearance, accent selection and themed dialogs

Windows PowerShell from the repository root. The initial checkout was clean on `main` at `9bb90d6669fb209f9480ed930b5e060898f2d622`, synchronized with `origin/main`. All runtime checks used disposable libraries, simulated service responses or mocked operations.

The constrained application test activates Light and Dark and all five accent controls, checks the primary and heading colors and semantic error color, retains the selected Settings tab and search query, and measures both metadata descriptions after the sidebar changes width. It verifies search visibility on all nine pages and Ctrl+F from the three pages without search, the Acquisitions shortcut, physical-copy context menu state and targeting, and the existing Settings, form, report and poster interactions. Fourteen dialog cases exercise confirmation outcomes, Escape, window closure, typed purge input, message wrapping, transient ownership, and nested grab and focus restoration.

| Command | Result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra tests/test_app_callbacks.py tests/test_main_pages.py tests/test_intake_ui.py tests/test_poster_status_transitions.py tests/test_provider_diagnostic.py --junitxml=build/h90-focused.xml` | 155 passed, 19 skipped, 13 failed during development. The failures involved the old label-frame hierarchy, theme options, color and menu expectations, a purge prompt mock, and a pairing-card assertion comparing an outer frame with an inner frame. |
| `.venv/Scripts/python.exe -m pytest -q tests/test_themed_dialogs.py --tb=short -o faulthandler_timeout=20` | 13 failed and 1 skipped when the transient owner assertion compared a Tcl window object with a string. The corrected comparison and dialog tests passed in the final full suite. |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short tests/test_app_callbacks.py tests/test_main_pages.py tests/test_intake_ui.py tests/test_poster_status_transitions.py tests/test_provider_diagnostic.py tests/test_themed_dialogs.py tests/test_settings_management.py --junitxml=build/h90-focused-final.xml` | 198 passed, 19 skipped, 0 failed, 25 warnings in 131.28 seconds |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/h90-desktop.xml` | **732 passed, 19 skipped, 0 failed, 25 warnings** in 207.50 seconds. Includes all 14 new dialog cases and the additional appearance control invocation and dynamic wrapping assertions. |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-clam]'` | 1 passed in a fresh process |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` | 1 passed in a fresh process |
| `.venv/Scripts/python.exe -m compileall -q src tests`, `.venv/Scripts/python.exe -m pip check`, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` and `git diff --check` | Passed |

Seventeen provider diagnostic cases retained their existing fixture skip because the expected Tcl/Tk `ttk/sizegrip.tcl` path is missing. The two remaining full suite skips affected Clam and Flatly sidebar initialization. Each passed separately in a fresh process; the full suite totals retain both skips. Existing ttkbootstrap deprecation notices were reported. A separate native Tk keyboard check verified Return on the default No button, Shift+Tab to Yes followed by Return, and restored parent focus after both outcomes.

### Preference restart and native visual checks

- `.venv/Scripts/python.exe -X utf8 build/review90-restart.py` opened five fresh application processes on a disposable library. New defaults were Light and Teal. Selecting Dark and Rose persisted across restart. Legacy Clam and Flatly each opened in Light with the saved Blue accent. A malformed accent loaded as Teal while Dark was retained. An unrelated saved shop URL survived each restart.
- `.venv/Scripts/python.exe -X utf8 build/review90.py current` exposed overly tall short prompts, fixed blue native indicator images and mobile guide horizontal overflow during constrained resizing. After correction, `.venv/Scripts/python.exe -X utf8 build/review90.py final` captured 56 images at 96 physical DPI. Dashboard and Preferences were inspected across all ten appearance combinations. Both appearances were inspected in the other Settings panels, Acquisitions, short delete and wrapped backup/currency dialogs. Synthetic covers and simulated pairing data were used throughout.
- At the 1280 by 850 default client and 1000 by 650 minimum client, the reviewed panels remained reachable. Five scrollable Settings tabs reported a complete horizontal view with expanded and collapsed sidebar at simulated Tk scaling 1.33, 1.67 and 2.0. Vertical scrolling remained available for longer content. The scale was changed within one native process; cached fonts limit what this establishes about physical display scaling.
- `.venv/Scripts/python.exe -X utf8 build/review90-menu.py menu` captured six native menus in Dashboard, Catalog and Inventory across Light and Dark. Dark Windows menus retain the light border and embossed disabled text. The explicit current-status marker remains visible. Native menu hover appearance was not independently verified.
- The local review contains 62 PNG captures, two comparison sheets and a ZIP whose entries passed an integrity check under `build/review90/final/`. Review artifacts and temporary library data are outside version control.

Owner review of native appearance, physical higher display scaling, live metadata providers, and native hover remain open. No production library data, Android code, release artifacts or application version were changed during these desktop checks. Hosted CI has not run for the local changes. The worktree remains modified and unstaged at the original commit.


## v2.0.0 release-readiness audit — December 27, 2026

Baseline `7ab8218ed004309e97149f25a0df9c61284ce6fa`, clean `main` synchronized with the local tracking ref and live remote. [Hosted CI run 17](https://github.com/hectordoesgorug/BookLedger/actions/runs/52005599645) reports success for Windows desktop and Flutter companion. The owner accepted the desktop visual refinement. The latest published stable release is v1.2.0; the desktop and Android source still declare `1.2.0` and `1.2.0+3` respectively. No versions or packages were changed.

### Environment and automated verification

Windows 11 x64, Python 3.14.6 x64, Tcl/Tk 8.6.15, native 96 DPI (Tk scale 1.3333). The existing active `.venv` differs from the Windows build pins: packaging 26.4 vs 26.3, Pillow 13.0.0 vs 12.3.0, PyInstaller hooks 2026.11 vs 2026.8, qrcode 8.3.1 vs 8.2, ttkbootstrap 2.2.10 vs 2.2.3, and zeroconf 0.154.1 vs 0.153.0. The existing ignored `build/ci78-venv` matches all eleven required package versions and imports current checkout source. Neither environment was upgraded or reconfigured. The Android toolchain is Flutter 3.50.0, Dart 3.14.0, Android SDK/build-tools 36.0.0, Android Studio JBR 25.0.4 and cached Gradle 9.3.1. Java, adb and apksigner are available by installed paths. Visual Studio is absent and is not required for the Android or Python desktop targets.

| Command (PowerShell, repository root unless noted) | Actual result |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/audit91/desktop.xml` | **732 passed, 19 skipped, 0 failed, 24 warnings** in 114.20 s |
| `$env:PYTHONPATH=(Resolve-Path src).Path; build/ci78-venv/Scripts/python.exe -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/audit91/desktop-pinned.xml` | **732 passed, 19 skipped, 0 failed, 24 warnings** in 127.19 s |
| `build/ci78-venv/Scripts/python.exe -m pytest -q -ra --tb=short --junitxml=build/audit91/focused.xml tests/test_metadata.py tests/test_archive_org.py tests/test_booktopia.py tests/test_hardcover.py tests/test_bigbook.py tests/test_provider_settings.py tests/test_credential_protection.py tests/test_mobile_incoming.py tests/test_mobile_connection.py tests/test_mobile_network.py tests/test_updates.py tests/test_update_download.py tests/test_update_archive.py tests/test_uuid_backup_restore.py tests/test_portable_packaging.py tests/test_currency.py tests/test_posters.py` | **345 passed, 0 skipped, 0 failed** in 13.75 s |
| `flutter pub get --enforce-lockfile` (mobile) | Exit 0; resolved committed lockfile. Two incidental generated Windows plugin ordering changes were restored to their original contents. |
| `flutter test --reporter expanded` (mobile) | **169 passed, 0 failed**, no skips reported |
| `dart format --output=none --set-exit-if-changed lib test` (mobile) | Exit 0; 40 files, 0 changed |
| `flutter analyze --no-fatal-infos` (mobile) | Exit 0, 21 informational Material import deprecations, 0 warnings/errors |
| `flutter test --no-pub --reporter expanded ../build/audit91/update_names_test.dart` (mobile) | 1 passed, synthetic coordinated v2.0.0 asset name selection |
| `.venv/Scripts/python.exe -m compileall -q src tests`, dependency consistency in both environments, `build/phase1-tools/actionlint.exe .github/workflows/ci.yml`, `git diff --check` | Passed |

The complete desktop suite exercises required validation, add/edit and copy identity, optional ISBN and manual metadata, duplicate titles/physical copies, photo handling, search/filter/sort, detail and copy actions, sale/void history, inventory and dashboard metrics, report charts and valuation, currency, logging and CSV, poster templates/export, settings, cancellation paths, portable storage, recovery, and backups. The focused suite includes the authenticated localhost HTTP transfer, batch ordering, idempotent requests, acknowledgment and recovery tests, alongside provider/credential and updater coverage. Flutter tests cover QR/manual pairing, reconnection, temporary capture/queue behavior, scan/manual/no-ISBN capture, photo controls, acknowledgement, failure/retry, settings and installer interface. Tests with fakes and local services have separate scope from physical phone acceptance.

### Diagnostic skip investigation

Both full suites skipped 17 provider diagnostic cases because the fixture derives `ttk/sizegrip.tcl` from `info library` (the Tcl script directory). The file is present beneath `tk_library` (the Tk script directory). An ignored probe with only that fixture path replaced, executed using `build/ci78-venv/Scripts/python.exe -m pytest -q -ra --tb=short -o faulthandler_timeout=25 --junitxml=build/audit91/diagnostic-probe.xml build/audit91/test_provider_diagnostic_probe.py`, produced **34 passed, 3 failed, 1 skipped**:

- Settings integration harness lacks the production mouse-wheel router and has stale UI assumptions.
- Deadline test uses the live Archive.org adapter with an asserted DNS failure; the actual query returned metadata and the UI reported Completed. `build/ci78-venv/Scripts/python.exe -m pytest -q -ra --tb=short build/audit91/test_diagnostic_deadline.py` injected a DNS failure into the adapter transport and passed the original deadline assertions (1 passed).
- Unexpected-response test expects Lookup error; the current contract and pure-status test both specify Invalid response. No application failure was demonstrated by that contradictory assertion.

The provider-change case skipped by intermittent Tk initialization in the probe passed in a separate fresh process (1 passed). Tracked tests were preserved. Correct the test infrastructure and verify its actual execution before candidate preparation. The two sidebar skips in each full run involved transient Tcl/Tk initialization. Separate fresh-process runs of the exact skipped cases (four invocations across the two environments, including repeated Flatly) passed individually. None of these separate results changes the full-suite counts or establishes that the intermittent initializing behavior has permanently resolved.

### v1.2.0 compatibility and storage blocker

The published tag `v1.2.0` resolves to `3561873822e41c30aaa5445aa37fdaac7a4382c6`. Exported tagged source/asset files into the ignored audit directory with `git archive --format=zip --output=build/audit91/v120-source.zip v1.2.0 src assets`. Using the tag source and pinned environment, `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/fixture.py seed` constructed a disposable schema-14 library with five physical copies (four active and one Trash), repeated ISBN copies, a manual ISBN-less entry, all four copy statuses, two sale records (one voided), synthetic photos, poster template/export, logo, custom genre/format/location, and legacy Flatly and unrelated settings. An initial seed rejected the external photo path as intended; staging the disposable photographs through the documented photo import workflow resolved the harness error. The seed's actual library verification and backup verification passed.

`build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/fixture.py verify` opened a copy through the current service layer, verified schema, complete relevant SQL tables and media SHA-256 hashes against the seed, copy UUID/ID, ordinals, statuses, search, sale void and revenue, and saved preferences. Undo Delete succeeded before application startup. It restored the exact v1.2.0 archive after disposable changes, verified the recovery-point archive and complete fixture integrity, and rendered a byte-identical poster export.

The native application startup exposed a **confirmed data integrity defect**. The targeted `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/native-audit.py` opened a fresh copy of the valid fixture and completed its visual, keyboard, menu hover, and existing media hash assertions, then failed database verification. The correctly trashed Copy ID 5 was referenced as `trash/5.jpg` before startup. After startup its stored path was `photos/5.jpg`, both photos existed, and the Trash entry remained. Database verification reported one noncanonical-path error and two unreferenced-file warnings.

Independent `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/trash-startup-repro.py` runs with current source and the exact tagged source both reproduced the valid-to-invalid transition, Undo Delete `FileExistsError`, and archive verification incorrectly accepting the inconsistent backup. `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/bad-archive-restore.py` restored an affected archive into a fresh disposable library; restore accepted it, while database verification failed. Service-level restoration of the untouched pre-startup archive restored valid integrity.

Root cause: `AppPaths.migrate_legacy_photos` selects every copy, requires `photos/{id}.jpg` regardless of Trash membership, copies from the existing managed path and updates the row. Ordinary startup calls the method unconditionally. Archive staged validation checks path safety and referenced-file existence but does not require canonical path agreement with Trash membership. Correct startup handling and pending-operation ordering; specify a safe, non-destructive recovery route for already affected libraries and archives, then enforce archive relationship consistency. Regression tests must cover Trash across application restart, subsequent Undo Delete, valid archive round trips and affected snapshot handling. See [the release-readiness checklist](docs/RELEASE_CHECKLIST_v2.0.0.md). Production source and production libraries were untouched.

For an independent native control, `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/active-only-restart.py first` and `... active-only-restart.py reopen` used a copy of the same fixture with the disposable Trash item restored before startup. Both processes passed. New appearance defaults resolved legacy Flatly to Light/Teal, Dark/Rose selection persisted after relaunch, the unrelated shop URL survived, photo and exported poster hashes matched the tagged fixture, and database verification passed both times.

### Native visual, input and scaling checks

The actual pinned Tk application was inspected at 1280×850 and 1000×650, with both sidebar states, and at the Add/Edit 960×700 minimum. The targeted 12 captures are in the ignored `build/audit91/visual/` directory. Light/Teal and Dark/Rose retained readable controls, internal panel titles, semantic statuses and the same synthetic artwork. At both sidebar widths the metadata tab had a complete horizontal view and wrapped labels; vertical scrolling reached longer content. Acquisitions navigation reached Mobile App Setup, hidden search Ctrl+F reached Catalog, and the modal Escape path restored focus safely. Native pointer hover on an enabled copy-menu entry used the active accent, and the disabled current-status entry retained its muted lettering and (Current) indicator even under hover. The native application checks exposed the startup Trash integrity failure described above; the visual assertions themselves completed.

The accepted earlier 62-capture Windows review covered all ten appearance/accent combinations and simulated Tk scaling 1.33, 1.67 and 2.0. This audit used physical 96 DPI (100%); physical 125%, 150%, 175% and 200% remain candidate checks requiring owner coordination. No system display setting was changed.

### Live metadata and release checks

The registry and defaults were verified as Open Library, Google Books, Archive.org, Hardcover, Booktopia and Bigbook; all except Bigbook enabled. Existing user configurations take precedence. No non-production credential was available in the inspected provider environment variables. Credential-dependent checks used missing credentials and the automated adapter failure fixtures; the production configuration was not opened or changed.

`build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/live-providers.py` sampled the public ISBNs 9780439708180 and 9781529381955, and a synthetic valid-checkdigit identifier 9780000000002. No key or paid API was used. The latter identifier unexpectedly returned an Open Library record and cannot be treated as an established nonexistent ISBN.

| Provider | Live or local unauthenticated result |
| --- | --- |
| Open Library | Retrieved all three query results, two known editions with seven and five populated fields (including ISBN), respectively. Synthetic identifier also matched a returned record. |
| Google Books | All three keyless lookups returned provider HTTP errors. A bounded confirmation using `build/ci78-venv/Scripts/python.exe -X utf8 build/audit91/update-and-google.py` identified HTTP 429; no successful keyless retrieval established. |
| Archive.org | One known edition retrieved title only, the other returned No data; the synthetic identifier returned No data. |
| Booktopia | One known edition retrieved eight populated fields, one HTTP error, synthetic identifier unverified; no raw live HTML relationship inspection. |
| Hardcover | Required-token result returned immediately without network access; authenticated live retrieval pending authorized credentials. |
| Bigbook | Required-key result returned immediately without network access; disabled by default, authenticated live retrieval pending authorized credentials. |

The public adapter results took 1.1–3.4 seconds for the sample. Provider ordering, partial results, timeout/failure, invalid credential classification and preservation of manual values were covered in the focused automated suite; current external HTTP outcomes and absent credentialed live results remain separate limitations. No provider expansion was undertaken.

Current GitHub release metadata returned v1.2.0 and all four published asset names. The actual source update checker reported Up to Date when given v1.2.0 Portable eligibility, and Unsupported Update with the current release information for source eligibility; release notes were present. The Python synthetic v2.0.0 release selection exercise accepted Portable, Fallback and Android names plus SHA256SUMS.txt; the separate Flutter synthetic test selected the exact coordinated Android name. These checks exercise parser rules with synthetic eligibility, not installed v1.2.0 downloads. Issue #22 stays open for the positive native path following a later eligible published stable release.

### Packaging readiness and decision

Both Windows PyInstaller specs (one-file and one-folder), portable staging script, asset and notice collection, source-external Zeroconf mechanism and Android release signing configuration were inspected. Pinned PyInstaller Tcl/Tk introspection reported runtime availability and 926 data files; its ttkbootstrap hook collects assets. All required package license files, Bootstrap Icons license, Zeroconf COPYING, Tk terms, and current Flutter engine notice file were present. The build script explicitly requires pinned versions in `.venv`; configure that environment before candidate building. Gradle wrapper 9.3.1, Java 25, package identity and external production signing requirements are documented; no private signing material was accessed. Candidate artifact creation, signature continuity, frozen launch, exact runtime resources, archive/checksum generation and isolated physical-device upgrade remain RC validation. No Android source, version declaration, published asset or GitHub issue was changed.

**Not ready for release candidate preparation.** Resolve the startup Trash and archive integrity defect and the tracked diagnostic fixture/coverage defect first. See [RELEASE_CHECKLIST_v2.0.0.md](docs/RELEASE_CHECKLIST_v2.0.0.md) for required resolutions, RC validation, post-release #22 work and deferred issues. The final checkout remains on the original commit with documentation changes only, unstaged, and no staged changes.

## Release-blocking corrections (December 27, 2026)

### Baseline and scope

Clean local `main` and `origin/main` at `0d6a37ca6b3b178baed3a8b7205a60e0e02ca570`; [hosted CI run 18](https://github.com/hectordoesgorug/BookLedger/actions/runs/52033883464) succeeded before correction. The earlier readiness audit evidence above remains the historical audit. The checkout used CPython 3.14.6 x64 in `build/ci78-venv`, matching all 11 Windows build dependency pins. Commands below were run from the repository root with `$env:PYTHONPATH=(Resolve-Path src).Path`. In the table, `python` denotes `build/ci78-venv/Scripts/python.exe`.

### Regression outcomes

| Command | Passed | Failed | Skipped | Evidence |
| --- | ---: | ---: | ---: | --- |
| `python -m pytest -q --tb=short tests/test_storage_integrity.py -k 'startup_migration_keeps or backup_rejects_affected or startup_defers'` | 0 | 4 | 0 | Before source corrections. Seven deselected. Demonstrated the original startup and archive defects and missing-source handling for interrupted Trash moves. |
| `python -m pytest -q -ra --tb=short tests/test_storage_integrity.py tests/test_portable_lifecycle.py tests/test_uuid_backup_restore.py` | 34 | 0 | 0 | Initial post-correction storage suite. |
| `python -m pytest -q -ra --tb=short tests/test_provider_diagnostic.py` | 37 | 0 | 1 | First corrected path/Settings/deadline test run. Transient Tk initialization reported missing `icons.tcl`, present on disk. |
| Same diagnostic command after reusing one Tk interpreter per module | 38 | 0 | 0 | All diagnostic cases executed. |
| `python -m pytest -q -ra --tb=short tests/test_storage_integrity.py` | 11 | 2 | 0 | Intermediate added recovery test assertions used `id` instead of `copy_id` in the details result. Corrected test field; both recovery paths passed afterward. |
| `python -m pytest -q -ra --tb=short -o faulthandler_timeout=30 tests/test_storage_integrity.py tests/test_portable_lifecycle.py tests/test_uuid_backup_restore.py tests/test_provider_diagnostic.py tests/test_main_pages.py` | 75 | 0 | 0 | Native constrained Settings/page regression completed despite a 30-second diagnostic stack dump while awaiting the child process. |
| `python -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/audit91a/desktop.xml` | **764** | **0** | **2** | Full pinned desktop suite, 766 collected, 146.97 seconds, 25 existing ttkbootstrap deprecation warnings. Log and JUnit evidence retained in ignored `build/audit91a/`. |
| `python -m pytest -q -ra --tb=short tests/test_storage_integrity.py tests/test_portable_lifecycle.py tests/test_uuid_backup_restore.py` | 38 | 0 | 0 | Final focused storage run, including 15 new cases with both pending legacy migration target cases. |

The full suite's two skipped cases were existing geometry tests, both from transient Tk initialization failures. The reported missing files (`ttk/sizegrip.tcl` and `ttk/scale.tcl`) exist beneath the actual Tk library. Each case passed independently in a fresh interpreter using these exact commands:

- `python -m pytest -q -ra --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[960x700+0+0-1.3333333333333333-flatly]'` — 1 passed.
- `python -m pytest -q -ra --tb=short 'tests/test_app_callbacks.py::test_catalog_grid_renders_fixed_width_cards_left_aligned_at_responsive_sizes[native-limits]'` — 1 passed.
- `python -m pytest -q -ra --tb=short tests/test_provider_diagnostic.py::test_provider_change_clears_isbn_field_and_previous_results` — 1 passed, confirming provider-change behavior in isolation.

The separate runs do not alter the recorded full-suite skip count or establish that the environment's intermittent Tk initialization problem has been permanently eliminated. The corrected diagnostic module had zero skips in both its final independent run and the full suite. The real Settings integration runs in a fresh process with isolated portable paths and a mocked mobile listener. It verifies the six tabs, controls, disabled actions, provider selection, callbacks and poster designer with the application's actual mouse-wheel router. Diagnostic network outcomes are deterministic, including injected Archive.org DNS failure during the deadline grace interval and a controlled late successful response suppressed after timeout. The unexpected-result classification follows the existing contract, Invalid response. External live-provider availability remains the separately documented readiness audit evidence.

### Storage and recovery evidence

The new `tests/test_storage_integrity.py` cases verify preservation of active and trashed managed JPEG hashes during repeated canonicalization and actual application startup, Trash/Undo Delete including copy identity and sale/void history, interrupted Trash/restore moves, legitimate legacy Trash photo conversion, pending legacy migration target validation, missing/conflicting references, affected snapshot rejection, and isolated library/archive recovery followed by verified backup and restore. Recovery fixtures use different JPEG hashes and confirm that a mismatched expected original hash stops before either file moves. The existing interruption/rollback and older schema tests passed.

Supplemental checks used only the ignored synthetic fixture and archive evidence originally generated by the readiness audit:

- `python -X utf8 build/audit91/fixture.py verify` — PASS, pristine exact-tag v1.2.0 backup verification and restore, five copies with one Trash entry, complete relevant SQL records, photo/logo/poster hashes, settings, recovery archive, and byte-identical poster export.
- `python -X utf8 build/audit91a/recover-audit-archives.py` — 2 affected archives rejected by the stricter verifier and recovered in separate disposable working copies. Both affected original and preservation ZIP hashes matched before and after recovery. A newly verified archive restored into a clean library, with every recorded table and managed file hash matching the pristine v1.2.0 fixture. Undo Delete restored the original Trash image bytes.
- `python -X utf8 build/audit91a/legacy-photo-archive.py` — PASS for two isolated checks: schema-13 archive with a legitimate legacy Trash JPEG name restored, was normalized to the correct canonical path and retained both identical JPEG files; an unsafe traversal-style photo reference was rejected before normalization. Both source ZIP hashes were unchanged.

The procedure is documented in [TRASH_PHOTO_RECOVERY.md](docs/TRASH_PHOTO_RECOVERY.md). Its filesystem preservation route remains usable when ordinary backup rejects an already-inconsistent library. A developer must confirm the original Trash photo and absence of unresolved storage operations before any reference correction. Unknown, missing or conflicting provenance requires preservation and review. No production library or backup repair was attempted.

### Other checks and disposition

- `python -m compileall -q src tests` — exit 0.
- `python -m pip check` — no broken requirements, exit 0.
- `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` — exit 0.
- `git diff --check` — exit 0; Git emitted line-ending conversion notices. Updated documentation reviewed against the coding-documentation-companion skill; repository-relative Markdown file links checked.
- No application version, Android source, schema version, snapshot format, production library, or existing published asset changed. No release package was built. Android results from the readiness audit are historical. Physical display scaling, exact frozen-package migration and recovery, and physical Android acceptance remain candidate-phase checks. Issue #22 remains open for post-release native update validation.

**Local conclusion:** both release blockers have been corrected and pass their local regression requirements. At the conclusion of that regression the changes were unstaged and uncommitted. They were subsequently committed as `5ceb1478c22118427b9c8697fcc0fbc3cd785bcc`; hosted CI run 19 passed and the corrections were accepted for candidate preparation.


## v2.0.0-rc1 versioning and package verification — December 27, 2026

The clean local and remote baseline was `5ceb1478c22118427b9c8697fcc0fbc3cd785bcc` on `main`. [Hosted CI run 19](https://github.com/hectordoesgorug/BookLedger/actions/runs/52036742199) completed successfully on the storage and provider-diagnostic corrections. The latest published release remained v1.2.0. The owner confirmed that Android version code 3 was the highest production-signed distributed build. Version declarations were updated to desktop 2.0.0 and Android 2.0.0+4. Schema 14, application ID, source functionality and dependency constraints were retained. The complete [candidate report](docs/RELEASE_CANDIDATE_v2.0.0-rc1.md) includes actual artifact sizes, checksums, build identity and physical-validation limits.

### Windows environment and desktop regression

The following commands ran from the repository root in the existing isolated x64 CPython 3.14.6 environment, matching all eleven `requirements-windows-build.txt` pins. `python` in the commands below denotes `build/ci78-venv/Scripts/python.exe`, with `$env:PYTHONPATH=(Resolve-Path src).Path` for tests. Tk and Tcl each reported 8.6.15.

| Command | Actual result |
| --- | --- |
| `python -m pip install --no-deps --no-build-isolation -e .` | Editable distribution installed at 2.0.0, no dependency upgrades |
| `python -m pytest -q -ra tests/test_release_version.py` | Initial run 2 passed, 1 failed due to a stale ignored source-tree egg-info version taking precedence over the refreshed editable package |
| `python -c "from setuptools import setup; setup(script_args=['egg_info'])"` and same release-version command | Metadata regenerated successfully; rerun 3 passed, 0 failed, 0 skipped |
| `python -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/rc92/desktop.xml` | **764 passed, 2 skipped, 0 failed**, 766 collected, 158.68 seconds, 24 existing ttkbootstrap deprecation warnings |
| `python -m pytest -q -ra --tb=short tests/test_release_version.py tests/test_portable_packaging.py tests/test_updates.py tests/test_update_archive.py tests/test_update_download.py tests/test_storage_integrity.py tests/test_uuid_backup_restore.py tests/test_portable_lifecycle.py tests/test_provider_diagnostic.py` | **146 passed, 2 skipped, 0 failed**, 148 collected |
| `python -m pytest -q -ra --tb=short tests/test_provider_diagnostic.py` | **38 passed, 0 skipped, 0 failed** |
| `python -m compileall -q src tests scripts` | Exit 0 |
| `python -m pip check` | No broken requirements |
| `build/phase1-tools/actionlint.exe .github/workflows/ci.yml` | Exit 0 |
| `git diff --check` | Exit 0 (line-ending conversion notices only) |

The full-suite transient Tcl/Tk initialization skips reported `button.tcl` and `init.tcl` load errors. Both skipped geometry cases passed separately in fresh processes:

- `python -m pytest -q -ra --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[1000x650+0+0-1.3333333333333333-flatly]'` — 1 passed.
- `python -m pytest -q -ra --tb=short 'tests/test_app_callbacks.py::test_sidebar_footer_fits_with_all_navigation_buttons_at_minimum_window_size[960x700+0+0-1.3333333333333333-clam]'` — 1 passed.

The focused suite's two transient Tk initialization skips involved update-page coverage (`tk.tcl` and `ttk/menubutton.tcl`). Both variants of the parametrized test were checked, along with the page cancellation test, in separate invocations:

- `python -m pytest -q -ra --tb=short 'tests/test_updates.py::test_update_page_reports_verified_download_and_storage_location[Portable]'` — 1 passed.
- `python -m pytest -q -ra --tb=short 'tests/test_updates.py::test_update_page_reports_verified_download_and_storage_location[Fallback]'` — 1 passed.
- `python -m pytest -q -ra --tb=short tests/test_updates.py::test_leaving_page_cancels_download_and_removes_its_poll` — 1 passed.

These independent reruns do not alter either suite's historical skip count. The intermittent Tk initialization limitation remains tracked.

### Android environment, release and regression

Commands ran in `mobile/` with Flutter 3.50.0, Dart 3.14.0, Gradle 9.3.1, JBR/OpenJDK 25.0.4 and SDK Build Tools 36.0.0. No toolchain or dependency upgrade was needed.

| Command | Actual result |
| --- | --- |
| `flutter pub get --enforce-lockfile` | Exit 0, existing lockfile retained |
| `flutter test --no-pub --reporter expanded` | **169 passed, 0 skipped, 0 failed** |
| `flutter test --no-pub test/update_service_test.dart test/update_check_action_test.dart --reporter expanded` | **43 passed, 0 skipped, 0 failed** |
| `flutter analyze --no-pub --no-fatal-infos` | Exit 0, 21 existing informational Material import deprecations, 0 warnings or errors |
| `dart format --output=none --set-exit-if-changed lib test` | 40 files, 0 changed, exit 0 |
| `git diff --exit-code -- pubspec.lock` | Exit 0 |
| `flutter build apk --release --no-pub` | First attempt failed at the missing configured keystore path; external properties `storeFile` corrected with owner authorization and other contents preserved; retry succeeded in 268.1 seconds |
| `flutter test --no-pub .dart_tool/bookledger_rc92_selector_test.dart --reporter expanded` | 1 passed using exact staged names and sizes in synthetic release metadata |

Flutter regenerated two Windows plugin registrants with ordering changes during package resolution. Both generated files were returned to their baseline byte content and line-ending convention, preserving Android source scope.

From `mobile/android/`, `gradlew.bat --version` reported Gradle 9.3.1 and JBR 25.0.4. The offline `gradlew.bat :app:dependencies --configuration releaseRuntimeClasspath --offline` report initially required the external signing environment even for the release configuration inspection. With the authorized signing environment it succeeded and identified AGP 9.1.1 and resolved Kotlin 2.4.10 (declared Kotlin plugin 2.4.0; Gradle's embedded Kotlin 2.2.21). The filtered module-artifact inventory ran through an ignored Gradle init script, `gradlew.bat -I ../../build/rc92/inspect-runtime.gradle :app:candidateRuntimeCoordinates --offline`, and resolved 94 external module coordinates with actual artifacts. Earlier inventory attempts failed because the init script ran in an included Gradle build without an app project, then because project artifact variants were ambiguous. Scoping the script and filtering external module components corrected those inspection-only failures. The separate textual release graph listed 101 non-constraint coordinates, including BOMs and multiplatform aliases. The Flutter engine and generated notice content match the previously published APK. The existing future-minimum, Kotlin/AGP migration and Java native-access notices remain visible.

### Candidate preparation and independent validation

Windows executables were built using the existing specs and pinned interpreter:

- `python -m PyInstaller --noconfirm --clean --distpath build/rc92/portable/BookLedger --workpath build/rc92/portable-work BookLedger-onefile.spec` — passed.
- `python -m PyInstaller --noconfirm --clean --distpath build/rc92/fallback --workpath build/rc92/fallback-work BookLedger.spec` — passed.

The Fallback output directory was copied into a new `Fallback/` staging root within the disposable build tree. The existing prepare script staged README, notices, licenses, portable directories, external Zeroconf source and the verified production APK in both bundles. The exact commands were:

- `python scripts/prepare_portable_distribution.py build/rc92/portable/BookLedger --apk dist/v2.0.0-rc1/BookLedger-v2.0.0-Android.apk`
- `python scripts/prepare_portable_distribution.py build/rc92/fallback/Fallback --apk dist/v2.0.0-rc1/BookLedger-v2.0.0-Android.apk`
- `Compress-Archive -LiteralPath build/rc92/portable/BookLedger -DestinationPath dist/v2.0.0-rc1/BookLedger-v2.0.0-Windows-x64-Portable.zip -CompressionLevel Optimal`
- `Compress-Archive -LiteralPath build/rc92/fallback/Fallback -DestinationPath dist/v2.0.0-rc1/BookLedger-v2.0.0-Windows-x64-Fallback.zip -CompressionLevel Optimal`
- `python build/rc92/validate_candidate.py generate` and `python build/rc92/validate_candidate.py verify` — both passed, including both CRC checks, the real updater archive validator, image and DLL/runtime inspection, x64 PE resources, embedded APK hash and coordinated asset selector. The manifest was generated from the final three payloads.
- `Get-FileHash -Algorithm SHA256 dist/v2.0.0-rc1/*` — independently matched every payload digest and checksum-manifest identity recorded in the [candidate report](docs/RELEASE_CANDIDATE_v2.0.0-rc1.md#exact-staged-assets).

SDK Build Tools 36.0.0 commands `apksigner.bat verify --verbose --print-certs`, `aapt2.exe dump badging`, `aapt2.exe dump xmltree <APK> --file AndroidManifest.xml` and `zipalign.exe -c -P 16 -v 4` verified the signed APK. The independently downloaded and manifest-verified v1.2.0 APK and the staged APK report the same production certificate SHA-256. The candidate is version 2.0.0 code 4, the manifest has no debuggable or test-only declaration, the existing FileProvider and permissions were verified, SDKs and ABIs matched v1.2.0, and ZIP alignment passed. Both APKs share the same 326-member layout; generated notice content matches the published APK byte-for-byte after decompression. Candidate APK CRC passed. The staged APK was checked again using apksigner after packaging. No APK was installed on a device.

The exact staged ZIPs were separately extracted and launched with isolated LOCALAPPDATA, APPDATA, TEMP and TMP settings. `python -X utf8 build/rc92/smoke_frozen.py Portable` and the corresponding `Fallback` invocation passed in both runs. The initial screen-coordinate capture did not show the target application, so it was discarded and the probe repeated with direct target-window capture and fresh extractions. The Portable child window and Fallback main window both displayed the 1280 × 850 Dashboard, application banner and icons, empty counters and Version 2.0.0 footer. Each isolated database reported schema 14, no copies and SQLite integrity ok, each created its portable configuration/backups paths, and each closed normally with exit 0. The Portable window belonged to child PID 36888 under parent 1416 in the final run, demonstrating process-tree-aware observation. The final captures are retained in the ignored smoke-recheck directories. No production data was opened or changed.

**Disposition:** ready for release candidate validation. All four candidate files are staged, independently verified and remain unchanged following final hashing. Exact package upgrade/recovery, physical display scaling and comprehensive Android device acceptance remain pending; Issue #22 remains open for positive native update verification after a later stable release. No release tag, publication, commit, push, device installation, schema or Android functionality change was performed.

## Pre-release performance correction — December 27, 2026

**Baseline:** clean `main` at `c655ab74e8279a399308250c9ca6da9c63e423d7`. [Hosted CI run 20](https://github.com/hectordoesgorug/BookLedger/actions/runs/52040046662) independently confirmed successful on that revision. The corrected source is under local review. Both measurement runs use the existing pinned source environment, Python 3.14.6 x64, Tcl/Tk 8.6.15, ttkbootstrap 2.2.3 and Pillow 12.3.0 on Windows 11 Home build 26300, Intel Core i5-10300H (4 cores, 8 logical processors), 16 GiB installed RAM (approximately 6.0 GiB available at initial inspection). The client was 1280 × 850 at 96 physical DPI, Dark appearance, Teal accent and expanded sidebar except for the explicitly collapsed scrolling run.

The original isolated demo contains 50 physical copies, 42 bibliographic records, 12 sales and 50 synthetic JPEG covers (1000 × 1500 pixels, 100,470–156,909 bytes). Read-only SQLite inspection and all 50 photo SHA-256 comparisons verified identical library content in the benchmark fixture and original. The ignored `build/performance92P/` directory contains fixture snapshots, instrumentation, raw JSON, logs and native screenshots. Each run receives a separate copy with isolated application/profile paths, disabled metadata sources and a mocked mobile connection service; no external-device/provider timings were included. The original demo and real library were outside the mutation tests.

### Reproduction and profiling

The supplied 61.77-second, 1280 × 880 screen recording showed repeated cover strips around 9.9 seconds, duplicated card text around 10.1 seconds and a normal frame shortly thereafter. It also showed an empty Catalog during a refresh. Independent direct Windows input and screen captures without recording software reproduced delayed repaint after scrollbar thumb movement. The exact repeated cover/text strips were absent in sampled native frames. The recording does not establish whether the strips originate in the application or capture/compositor path.

The baseline profiled one 50-card refresh at 2,786 ms. The following costs are inclusive and overlap where the same call invokes another timed operation.

| Catalog cost | Calls | Inclusive ms |
| --- | ---: | ---: |
| Retrieval and duplicate-copy numbering | 1 | 1.78 |
| Complete thumbnail processing | 50 | 1,378.46 |
| Pillow open | 50 | 16.07 |
| Decode/load | 100 | 601.95 |
| RGB conversion | 50 | 680.55 |
| Fit/crop/resize | 50 | 646.49 |
| Status overlay | 50 | 3.97 |
| Tk image creation (covers and badges) | 100 | 17.18 |
| Card/child widget construction | 570 | 227.02 |
| Font measurements | 416 | 10.53 |
| Rounded badges | 50 | 30.10 |
| Card build including thumbnail processing | 1 | 1,698.19 |
| Rendering including removal/rebuild | 1 | 1,996.12 |
| Tk idle/geometry work | 3 | 734.91 |
| Grid placement | 1 | 0.35 |

The render time outside card building was approximately 298 ms, including old-card destruction. The baseline Settings transition/all-tab profile separately measured workspace destruction at 326 ms. The thumbnail cache addresses the dominant repeated CPU cost, and unchanged sorted results reuse card/image objects. At the corrected full-refresh profile, the identical visible results required only database retrieval and fingerprint checks. No cover decode or widget reconstruction occurred.

Baseline Settings construction profile (all six tabs, initial navigation and selection): Mobile App Setup 24.98 ms, Metadata Sources 36.78 ms, API Management 15.67 ms, Storage and Backup 11.30 ms, Poster Setup 16.00 ms, Preferences 118.95 ms. Preferences performed 25 genre/format assignment queries and 8 location assignment queries totaling 18.58 ms. All-tab profiling measured 466 widget constructions (182.77 ms) and 2,524.67 ms inclusive Tk idle/geometry time. Mobile status presentation used the fixture service. Poster initialization used local fixtures. The substantial aggregate geometry/rendering cost justified first-selection construction, while the assignment-count queries, poster builder and mobile builder did not establish a separate optimization requirement.

During profiled scrolling, 84 baseline wheel dispatches took 2.37 ms inclusive, 35 canvas configure calls took 0.84 ms, and no grid layouts fired. The same run spent 845.43 ms in 88 Tk idle/geometry calls. The corrected run removed the redundant scroll-region configure calls. The remaining latency occurs primarily during Tk event and idle processing, with embedded child-window movement and repaint the leading suspected cost. These measurements cannot partition child-window rendering from Windows composition. Wheel dispatch, database retrieval and repeated grid placement were ruled out as dominant costs for this fixture. The precise cause of recording strips remains unestablished.

### Measurements

The benchmark times each action through Tk idle and event processing, then checks mapped Catalog results or the selected Settings tab. It measures elapsed wall time and process CPU time, including synchronous UI-thread work, using the same pinned source execution environment before and after correction. It runs 20 Dashboard → Catalog → Settings → Dashboard cycles, four Inventory → Catalog cycles, five sort/filter/search cycles, one first/repeat visit per sub-tab and native-canvas scroll operation sequences in both sidebar configurations. CPU time is process CPU milliseconds, not whole-system CPU utilization. Wall time is an estimate of synchronous user-visible stalls, not a frame-level paint trace. A separate direct screen probe uses physical cursor positioning and native wheel/drag messages verified against the benchmark process window.

The first Catalog visit can reuse the five recent Dashboard thumbnail pixels. Cold cover decoding still contributes to its remaining latency. First selection of deferred Settings tabs can be slower because each tab now performs its own construction, while visits that never select a tab avoid this cost entirely.

The table compares `baseline/measurements.json` with the identical 20-cycle protocol repeated on the final corrected source in `corrected-final/measurements.json`. The earlier `corrected/` run is also retained as evidence. Each first/repeat tab selection is a single observation. Mobile App Setup's first selection is included in Settings entry.

| Operation | n | Baseline median / max ms | Corrected median / max ms | Median change | Median CPU ms, baseline / corrected |
| --- | ---: | ---: | ---: | ---: | ---: |
| Catalog first entry | 1 | 2918.2 / 2918.2 | 2596.6 / 2596.6 | −11.0% | 2625.0 / 2281.2 |
| Catalog repeated entry | 20 | 2724.3 / 3249.8 | 1360.7 / 2173.1 | −50.1% | 2375.0 / 1109.4 |
| Inventory to Catalog | 4 | 2544.5 / 2832.0 | 1295.6 / 1304.9 | −49.1% | 2234.4 / 1046.9 |
| Catalog to Settings first | 1 | 2078.5 / 2078.5 | 979.7 / 979.7 | −52.9% | 1578.1 / 796.9 |
| Catalog to Settings repeated | 20 | 1831.6 / 2009.2 | 1028.7 / 1188.1 | −43.8% | 1539.1 / 843.8 |
| Settings to Dashboard | 21 | 975.4 / 1214.4 | 713.7 / 1163.6 | −26.8% | 843.8 / 656.2 |
| Inventory entry | 4 | 966.3 / 1002.7 | 980.3 / 1187.2 | +1.5% | 773.4 / 796.9 |
| Catalog sort | 5 | 2736.1 / 2939.3 | 197.4 / 203.0 | −92.8% | 2343.8 / 187.5 |
| Catalog filter | 5 | 674.5 / 925.0 | 487.8 / 512.2 | −27.7% | 468.8 / 343.8 |
| Catalog filter clear | 5 | 2398.0 / 2863.2 | 1023.7 / 1038.2 | −57.3% | 2125.0 / 796.9 |
| Catalog search | 5 | 476.3 / 893.8 | 410.6 / 537.2 | −13.8% | 296.9 / 250.0 |
| Catalog search clear | 5 | 2426.3 / 2852.5 | 1026.4 / 1091.9 | −57.7% | 2140.6 / 812.5 |
| Metadata Sources first | 1 | 507.8 / 507.8 | 608.1 / 608.1 | +19.7% | 468.8 / 468.8 |
| API Management first | 1 | 414.3 / 414.3 | 536.0 / 536.0 | +29.4% | 359.4 / 500.0 |
| Storage and Backup first | 1 | 302.9 / 302.9 | 238.8 / 238.8 | −21.1% | 296.9 / 234.4 |
| Poster Setup first | 1 | 486.8 / 486.8 | 602.0 / 602.0 | +23.7% | 281.2 / 578.1 |
| Preferences first | 1 | 572.7 / 572.7 | 745.3 / 745.3 | +30.1% | 515.6 / 687.5 |
| Mobile App Setup repeat | 1 | 169.0 / 169.0 | 191.4 / 191.4 | +13.3% | 156.2 / 156.2 |
| Metadata Sources repeat | 1 | 207.7 / 207.7 | 189.6 / 189.6 | −8.7% | 187.5 / 187.5 |
| API Management repeat | 1 | 169.6 / 169.6 | 148.9 / 148.9 | −12.2% | 156.2 / 140.6 |
| Storage and Backup repeat | 1 | 160.0 / 160.0 | 125.5 / 125.5 | −21.5% | 125.0 / 125.0 |
| Poster Setup repeat | 1 | 198.1 / 198.1 | 144.0 / 144.0 | −27.3% | 187.5 / 125.0 |
| Preferences repeat | 1 | 398.3 / 398.3 | 366.0 / 366.0 | −8.1% | 312.5 / 281.2 |
| Expanded wheel | 24 | 43.8 / 57.6 | 44.3 / 58.3 | +1.0% | 46.9 / 46.9 |
| Expanded scrollbar position | 13 | 75.6 / 95.0 | 73.6 / 89.5 | −2.6% | 62.5 / 78.1 |
| Expanded wheel burst (net zero) | 5 | 13.2 / 13.9 | 12.8 / 13.5 | −3.0% | 15.6 / 15.6 |
| Collapsed wheel | 24 | 48.8 / 69.2 | 45.4 / 62.5 | −7.0% | 46.9 / 46.9 |
| Collapsed scrollbar position | 13 | 71.2 / 91.7 | 73.2 / 85.3 | +2.7% | 78.1 / 62.5 |
| Collapsed wheel burst (net zero) | 5 | 11.7 / 12.3 | 13.1 / 14.0 | +12.0% | 15.6 / 15.6 |

Identical-result profile wall time fell from 2,786.30 to 4.08 ms. Settings selection of all six tabs in one visit, including the navigation, took 3,966.90 vs 3,662.13 ms. Profiled scroll sequence wall time was 2,039.90 vs 1,977.17 ms. The baseline/corrected wheel-dispatch inclusive totals were 2.37/3.82 ms and Tk idle/geometry totals were 845.43/784.45 ms in the respective scrolling profiles. The broader scrolling gain is limited. Inventory timings remain comparable with the baseline, with only four samples.

### Native verification and resource stability

The direct screen probe used slow and fast wheel input, direction reversals, both full-collection endpoints and seven scrollbar thumb positions. Baseline first single wheel input took 44.4 ms, compared with 43.1 ms in the first corrected run and 59.0 ms in the final corrected run. Baseline and final corrected 9–15 event bursts through the full collection took 51.5–93.9 ms and 52.5–94.5 ms respectively. All sampled wheel screenshots showed settled content. Seven of seven baseline drag captures and six of seven drag captures in each corrected run changed after the next Tk event pump. The before/settled screenshots showed a prior complete viewport followed by the expected current viewport. No sampled screenshot showed repeated strips, overlapping cards or unexpected blank sections. The delay remains reproducible. The initial native baseline probe was restarted after its harness's fixed wheel count was insufficient to reach the collection end; the completed retry used bounded repeated bursts to verify both endpoints.

The corrected native run also exercised sort and filter scrolling, resize, collapsed sidebar, light/Blue and dark/Teal appearance followed by returning to Catalog, Inventory's 50 rows, cover replacement, Sold transition, Trash removal and LIFO restore. Copy IDs, result counts, the restored Sold indicator and restored thumbnail pixels were verified in the disposable fixture. Zero Tk callback errors were recorded. Native captures and timing data are in `build/performance92P/baseline-retry-native/`, `build/performance92P/corrected-native/` and `build/performance92P/corrected-final-native/`. Physical high-DPI, other Windows systems, live paired hardware and larger collections remain unverified.

All 15 matching 1280 × 850 settled baseline/final-corrected window captures were pixel-identical, including the first Catalog view and seven scrollbar positions in each sidebar configuration. This verifies the observed Catalog visual design and settled scroll positions at the tested appearance and resolution.

The corrected thumbnail cache holds Pillow pixels, bounded at 64 entries, with 50 entries after warm-up on this library. Catalog destroys its own Tk images and card handles when leaving the page. Settings starts with one scroll registration and only the Mobile App Setup tab's contents; selecting remaining tabs creates their contents once per visit. The benchmark detected accumulating references to destroyed Catalog action buttons before correction and bounded page-scoped references afterward. Tk/process memory can fluctuate after page destruction and allocator reuse.

| Resource snapshot | Workspace widgets | Card refs / live cards / cover refs | Tk images | Scroll regions / pending callbacks | Action button refs | Working set MiB | Cache entries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline Catalog cycle 1 | 589 | 50 / 50 / 50 | 255 | 1 / 1 | 4 | 93.71 | 0 |
| Baseline Catalog cycle 10 | 589 | 50 / 50 / 50 | 270 | 1 / 1 | 22 | 94.65 | 0 |
| Baseline Catalog cycle 20 | 589 | 50 / 50 / 50 | 290 | 1 / 1 | 42 | 95.77 | 0 |
| Baseline Settings cycle 20 | 467 | 50 / 0 / 50 | 245 | 9 / 3 | 42 | 90.54 | 0 |
| Baseline Dashboard cycle 20 | 103 | 50 / 0 / 50 | 255 | 1 / 1 | 43 | 94.07 | 0 |
| Baseline final Catalog | 589 | 50 / 50 / 50 | 260 | 1 / 1 | 56 | 96.66 | 0 |
| Corrected Catalog cycle 1 | 589 | 50 / 50 / 50 | 250 | 1 / 1 | 1 | 102.25 | 50 |
| Corrected Catalog cycle 10 | 589 | 50 / 50 / 50 | 250 | 1 / 1 | 1 | 102.59 | 50 |
| Corrected Catalog cycle 20 | 589 | 50 / 50 / 50 | 250 | 1 / 1 | 1 | 102.61 | 50 |
| Corrected Settings cycle 20 | 50 | 0 / 0 / 0 | 155 | 1 / 2 | 0 | 88.60 | 50 |
| Corrected Dashboard cycle 20 | 103 | 0 / 0 / 0 | 165 | 1 / 1 | 1 | 89.86 | 50 |
| Corrected final Catalog | 589 | 50 / 50 / 50 | 255 | 1 / 1 | 1 | 102.95 | 50 |

The corrected final Catalog working set is 6.29 MiB higher (+6.5%), and warm Catalog working set changes by only 0.36 MiB between cycles 1 and 20. The additional decoded RGB data accounts for bounded cache warm-up. Repeated cycles retained the same 50 live cards, 250 Tk images and one region, callback and action-button reference while Catalog was visible. Destruction released all Catalog card and cover refs in Settings and Dashboard. Full resource samples are retained in each benchmark JSON.

### Automated regression

Commands ran from the repository root with `build/ci78-venv/Scripts/python.exe` and `PYTHONPATH=src`.

| Check | Actual result |
| --- | --- |
| `python -m pytest -q -ra --tb=short tests/test_app_callbacks.py tests/test_main_pages.py tests/test_provider_diagnostic.py tests/test_scrolling.py` (initial correction) | 149 passed, 2 skipped, 0 failed |
| `python -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/performance92P/desktop.xml` (initial correction) | 765 passed, 2 skipped, 0 failed |
| `python -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/performance92P/desktop-final.xml` (final source) | **766 passed, 1 skipped, 0 failed**, 25 warnings; 137.62 s |
| Fresh-process final skipped case rerun | 1 passed, 0 skipped, 0 failed |
| `python -m compileall -q src tests` | Passed |
| `python -m pip check` | No broken requirements |
| `git diff --check` | Passed |

Final skip: the existing minimum-size sidebar geometry parameter `1000x650+0+0-1.3333333333333333-bootstrap-light` reported intermittent Tcl initialization failure (unable to read `init.tcl`). It passed individually in a fresh process. Warnings include existing ttkbootstrap legacy theme and window argument deprecations. The final full suite covers the new cache reuse, bounds, replacement and status/dimension invalidation, failed-decode retry, card reuse and copy-specific context-menu targeting, lazy Settings initialization, unsaved-edit and refresh semantics, status trace destruction, responsive Catalog geometry, native controls, appearance preferences, mobile setup navigation, Dashboard, Inventory and existing scrolling behavior. Source-native simulated DPI checks do not constitute physical high-DPI acceptance.

The CI workflow, dependency declarations and lock/pin files were inspected and have no diff. The mandatory desktop pytest invocation and pinned dependency consistency were exercised locally. A separate YAML syntax/lint tool was unavailable in the environment, and no dependency was installed for this check. Hosted CI #20 covers the baseline only. The corrected source requires its own hosted run after owner-authorized integration.

### Release disposition

All three rc1 payload hashes and the manifest hash were independently recalculated and matched the [candidate report](docs/RELEASE_CANDIDATE_v2.0.0-rc1.md#exact-staged-assets). The original demo's 50 photo digests and copy, book and sale rows match the fixture snapshot. rc1 remains historical because the intended source has changed. No candidate was rebuilt.

The result is **partially resolved**. Measured navigation and Catalog refresh improvements address repeated decoding, unnecessary card rebuilds and eager hidden-tab construction. Native scrollbar drag repaint remains delayed and scroll timing is essentially unchanged. The 50-copy fixture does not establish performance at larger sizes. Further changes to how the embedded card hierarchy is mapped/rendered require owner review, with Issue #11 remaining open. The corrected source needs owner acceptance and hosted CI before separately authorized replacement packaging, exact-package validation and publication.

## Catalog viewport rendering and 800-copy stress test

The previous performance-corrected baseline was clean `main` at `93b6c232ede6e542c57717eb0fe140f39471799d`. The new source introduces `bookledger.ui.catalog_view.CatalogViewport`: the full result set determines the scroll extent, but only visible and adjacent-row cards are realized. Native card widgets are reused with updated copy-specific content. A bounded worker pool decodes uncached photographs, while only Tk's event thread constructs Tk images or updates widgets. Representative text shapes determine the equal card height without building the entire result set.

### Environment and fixture

The matched source benchmark uses the pinned Windows x64 environment (Python 3.14.6, Tcl/Tk 8.6.15, ttkbootstrap 2.2.3, Pillow 12.3.0), Windows 11 on Intel Core i5-10300H with 16 GB RAM, 1280 × 850 client, physical 96 DPI, Dark appearance, Teal accent, and expanded sidebar unless specifically varied. Baseline source and assets were copied before editing. No release or demo executable was rebuilt.

The ignored `build/stress800/fixture/` contains 800 physical copies, 672 bibliographic records, 192 sales, 544 single-copy titles and 128 duplicate pairs. Status counts are 352 Available, 160 Listed, 192 Sold and 96 Not for Sale. Sixteen cohorts reproduce the original synthetic metadata and JPEG design distribution with distinct physical IDs, canonical photo paths and fictional archive title suffixes. All 800 photos are separate 1000 × 1500 JPEG files, using the 42 original cover designs. This tests the cost of a large photo/card collection, with limited artwork diversity compared with a real 800-title library. SQLite integrity and foreign-key checks passed. Each benchmark/probe uses an independent copy, isolated profile, disabled metadata sources and injected mobile service, with no live provider or device traffic. The original demo is preserved.

### Measured performance

`build/stress800/benchmark.py baseline` and `build/stress800/benchmark.py recycled` ran with the same pinned interpreter, fixture and test sequence. Entry and navigation, sort, search, filter, native Canvas wheel units, scrollbar positions, resize and sidebar changes are timed through Tk event and idle processing. The viewport run also waits for visible cover loads to finish. The earlier `corrected/` run measured the initial viewport implementation before card recycling. Raw timings, process CPU time, resource snapshots and captures are retained with each run.

| Operation | Samples per run | Baseline median / maximum (ms) | Viewport median / maximum (ms) | Median change | Viewport UI median (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| First Catalog entry | 1 | 42228.1 / 42228.1 | 975.5 / 975.5 | −97.7% | 891.8 |
| Repeated Catalog entry | 2 | 40143.3 / 40366.9 | 884.3 / 898.1 | −97.8% | 884.3 |
| Leave Catalog | 3 | 10232.0 / 10251.4 | 797.2 / 936.4 | −92.2% | 797.2 |
| Sort | 3 | 6872.0 / 6886.0 | 230.9 / 438.9 | −96.6% | 230.9 |
| Wheel step | 40 | 247.6 / 334.0 | 62.5 / 177.3 | −74.8% | 62.5 |
| Scrollbar jump | 11 | 296.0 / 367.0 | 353.9 / 409.4 | +19.6% | 227.3 |
| Filter (80 copies) | 1 | 13344.6 / 13344.6 | 379.4 / 379.4 | −97.2% | 274.0 |
| Clear filter (800 copies) | 1 | 40378.5 / 40378.5 | 415.8 / 415.8 | −99.0% | 415.7 |
| Search (32 copies) | 1 | 11858.6 / 11858.6 | 380.8 / 380.8 | −96.8% | 265.2 |
| Clear search | 1 | 40459.6 / 40459.6 | 409.3 / 409.3 | −99.0% | 409.2 |
| Resize | 2 | 7017.3 / 7205.9 | 222.3 / 256.6 | −96.8% | 222.3 |
| Collapse sidebar | 1 | 625.0 / 625.0 | 160.4 / 160.4 | −74.3% | 160.3 |
| Expand sidebar | 1 | 561.3 / 561.3 | 157.8 / 157.8 | −71.9% | 157.8 |

The baseline's event-queue completion metric overstates its distant-scroll visual readiness: the matched middle capture shows badges over cover images and an incomplete next row, and its bottom capture is blank. The corrected middle and bottom captures render the expected cards. First-entry and returned-top baseline/corrected captures are RGB pixel-identical. The initial viewport implementation measured median jump UI/cover-ready times of 438.9/556.3 ms. Recycling reduced these to 227.3/353.9 ms. A cold jump still needs asynchronous cover loading, so visible-cover completion takes longer than the baseline event-queue metric even though synchronous UI processing is shorter. Normal wheel steps improve substantially, but native input can still take longer than a smooth animation frame.

| Resource | Baseline | Viewport |
| --- | ---: | ---: |
| Live Catalog cards, first entry | 800 | 15 |
| Live Catalog cards, sampled benchmark jumps | 800 | 15–20 |
| Workspace widgets, first entry | 9,109 | 185 |
| Tk images, first entry | 1,745 | 170 |
| Working set, first entry (MiB) | 406.50 | 89.10 |
| Highest sampled working set (MiB) | 415.19 | 115.75 |
| Final Catalog working set (MiB) | 330.11 | 98.51 |
| Final Dashboard working set (MiB) | 171.13 | 97.68 |

The cache remained bounded at 64 decoded thumbnails. The sampled Catalog had one registered scroll region and one or two pending callbacks (the existing application poll and an optional cover poll). Leaving Catalog released its live cards. Process memory readings are snapshots, rather than an allocator peak guarantee.

### Native verification

The direct Windows probe `build/stress800/native_probe.py recycled-retry` used native wheel messages and scrollbar drag input with target-window PID validation, without video recording. It produced 28 observation records and zero callback errors. The initial probe required a retry because its harness checked readiness before the final direct dragging event had settled. The completed probe reached both collection ends and all sampled jump locations, exercised slow wheel, 25-event burst and rapid reversal, reverse sort, filter, resize, collapsed sidebar and Light appearance. The visible set held at most 25 native cards. The settled screenshots were reviewed and contained the expected cover, title, genre, status treatment and permanent Copy ID. Slow wheel input took 63.9 ms, the 25-event burst 307.8 ms, and 14-event reversal 253.2 ms. Native drag input processing ranged from 0.2 to 402.9 ms across seven samples; captures taken during active dragging or loading could change before settling. No repeated strips or blank settled viewport were reproduced on the corrected native run.

The complete traversal `build/stress800/traverse.py traversal` stepped through all 160 logical rows, checked that each visible card was bound to its actual Copy ID, footer ordinal and available cover, and visited all 800 distinct physical copies. It realized at most 20 cards with zero callback errors. Median ready time per logical row was 150.31 ms, maximum 220.57 ms. Sampled working set ranged from 89.38 to 118.41 MiB, ending at 94.29 MiB. Earlier 50-copy reference captures were also reproduced in a separate disposable source run: all 15 first-entry and expanded/collapsed scrollbar-position captures remained RGB pixel-identical at 96 DPI. Evidence is retained at `build/stress800/traversal/` and `build/stress800/visual50/`.

Post-run read-only SQL checks confirmed exact equality of book, copy, sale, Trash and storage-operation rows and all 800 managed photo digests across the original stress fixture, baseline, recycled benchmark and completed native probe. All checked databases passed SQLite integrity and foreign-key checks. The previous 50-copy demo executable and all four rc1 asset digests were independently rechecked against recorded hashes.

### Regression checks

Commands ran from the repository root using `build/ci78-venv/Scripts/python.exe` and `PYTHONPATH=src`.

| Check | Result |
| --- | --- |
| `python -m pytest -q -ra --tb=short tests/test_app_callbacks.py -k 'catalog or thumbnail or workspace_clear or dashboard_metrics'` | 29 passed, 81 deselected, 0 failed |
| `python -m pytest -q -ra --tb=short -o junit_logging=system-out --junitxml=build/stress800/desktop.xml` | **768 passed, 1 skipped, 0 failed**, 25 warnings; 139.74 s |
| Fresh-process rerun of skipped geometry case | 1 passed |
| `python -m compileall -q src tests` | Passed |
| `python -m pip check` | No broken requirements |
| `git diff --check` | Passed |

The single skip was the existing minimum-size sidebar geometry test for `960x700+0+0-1.3333333333333333-clam`, with an intermittent `tcl_findLibrary` initialization error. Its isolated rerun passed. Regression coverage includes bounded realization, complete scrolling, sort/filter and empty states, responsive card geometry, exact recycled copy targeting, cache invalidation and failed-photo retry, and closing during background cover work. The existing desktop suite also exercises Dashboard, Settings, inventory, storage and nested wheel routing. The CI workflow and dependency pins have no changes. Hosted CI must run on the reviewed source.

The full 800-copy fixture remains a disposable stress case. The measured improvements address entry, sorting/filtering, widget scaling, layout, ordinary wheel input and distant viewport completeness. The remaining cold-cover and native repaint latency deserves owner acceptance on the intended frozen package. Physical high DPI, a real 800-copy collection with distinct full-resolution photographs, live devices and hosted CI remain unverified.
