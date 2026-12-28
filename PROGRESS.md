# Development and release status

## v2.0.0 development - Dear PyGui desktop migration

Dear PyGui has been selected to replace ttkbootstrap for the desktop because the 800-copy comparison demonstrated materially better Catalog responsiveness. Development is isolated on a migration branch while the stable baseline and frozen release candidate remain intact. The new source entry point and service-backed renderer do not import Tkinter.

The initial source integration renders all nine navigation pages and six Settings tabs. A local source-level smoke run traversed all 800 Catalog identities, opened Details and Edit windows, and verified the Tkinter module was not loaded. A separate disposable library test created a physical copy, edited its price, returned to 800 active copies after moving the test record to Trash, and passed database and backup verification. Two focused service initialization and sort-order tests passed.

The migration branch has subsequently switched the normal desktop launcher and both packaging specifications to Dear PyGui. Mobile setup, incoming-capture handling, metadata and credential testing, update download, configuration lists, currency conversion, poster preview, and storage actions now have Dear PyGui workflows backed by the original services. Actual mouse clicks verified all nine navigation destinations, collapsed navigation and a Catalog context menu; all six Settings tabs and appearance changes rendered. Real phone pairing, live provider calls, complete workflow equivalence, integrated graphics, and manual acceptance remain unverified. Test with an explicit isolated library before using a live library.

The subsequent visual pass used the previously captured ttkbootstrap screens as references for the shell, Catalog cards and filters, Inventory, dashboard, reports, Add/Edit forms, dialogs, and all six Settings tabs. Dear PyGui renders these controls with its own native widget styling; pixel-identical rendering and every gesture are not asserted. The legacy code and ttkbootstrap dependency remain development-only for regression comparison and are excluded from both Windows runtime packages.

Verification on Windows: the full pinned regression suite passed 771 tests before the final visual adjustments; seven focused tests (including the two additional session tests) and the final interactive source smoke check passed. The latter rendered nine pages, traversed all 800 Catalog identities, opened Details/Edit, and verified database integrity. Direct interaction verified navigation, Add Book, Catalog context menu, six Settings tabs, and appearance controls. Synthetic isolated-library checks covered create/edit/trash, backup verification, incoming capture identity and poster export. Both rebuilt Windows packages launched successfully using a fresh isolated 800-copy/672-title fixture with clean SQLite integrity and foreign-key checks. Neither package archive contains the Tkinter/ttkbootstrap runtime, and both contain the original signed Android APK unchanged. Exact workflow parity, physical phone pairing, live metadata, integrated graphics, and manual visual acceptance remain pending; this development checkpoint does not authorize release.

## v2.0.0 development - compact desktop controls

The collapsed sidebar displays the app icon. Quick actions, Acquisitions and user-guide shortcuts use rounded, defined icon buttons; Catalog has a stronger collection subheading. Copy menus use compact, left-aligned rows and retain dismissal and disabled current-status behavior. Sale History columns stretch with the workspace. Mobile setup instructions and Customize accent controls fit more compactly, and the About repository action is vertically centered and bold.

The Windows regression suite passed 772 tests with two legacy Tk geometry skips during this pass. Subsequent direct interaction verified navigation, menus, sorting, selection and Settings; window geometry checks verified the compact eight-action menu, collapsed branding and proportional Sale History widths at 1,280 and 1,820 pixels. A rebuilt portable package excludes Tkinter and is available for isolated manual inspection.

## v2.0.0 development - modal viewport bounds

Dear PyGui modal windows previously allowed dragging the Add/Edit form outside the visible parent window, leaving the workspace blocked by an inaccessible dialog. Modal coordinates and oversized dimensions are now constrained to the visible client area while preserving movement, existing scrolling, controls and unsaved form state.

The focused Windows dialog smoke check on the isolated 800-copy fixture passed position checks at all four edges, reduced viewport sizing, Add/Edit opening and unsaved input preservation; database integrity passed. The full interactive smoke rendered all nine pages but timed out waiting for a distant Catalog scroll layout before reaching the dialog checks. Physical mouse-drag acceptance in the rebuilt portable candidate remains pending.

## v2.0.0 development - fixed centered dialogs

The single-viewport Dear PyGui renderer cannot display dialogs outside the native main window. All seven application modal types now use fixed, non-movable, non-collapsible windows centered in the visible workspace. Preferred dimensions are restored when the viewport expands again, and the modal backdrop dims the inactive workspace. Native Windows file pickers remain independent. Workspace navigation shortcuts are blocked while an application modal exists.

Focused Windows verification on the isolated 800-copy fixture checked all seven modal geometries, the Add/Edit resizing and unsaved-input behavior, and the visible backdrop against an unoccluded screenshot. The existing nested discard notice was found not to render over an open form in a direct source invocation; nested dialog behavior remains an outstanding workflow acceptance item. The earlier hosted Windows and Flutter checks passed for the modal bounds checkpoint.

## v2.0.0 development - dialog dismissal and shutdown recovery

Root modal stacking could prevent an unsaved-form confirmation from rendering. The previous modal is now suspended without deleting controls, the confirmation receives focus, and dismissing it restores the previous modal with its unsaved content intact. Confirm executes the existing action; cancel and Escape restore the form without saving. Viewport geometry is no longer queried after native window shutdown.

Focused isolated-library verification covered untouched Add cancellation, dirty Add discard confirmation, cancellation via button callback and Escape, confirmed discard, retained form values, and database integrity. A native Win32 close message with a confirmation open exited the render loop without the reported assertion. The rebuilt portable candidate launched with the 800-copy library; physical button acceptance remains manual.

## v2.0.0 development - book details and intake layout

The read-only Details modal restores the established cover, copy-code, status and price block; inline bold labels; larger title; section headings; and bottom-right Close action. Blank optional fields are omitted as in the original view. Clicking its backdrop dismisses the Details modal without navigating the workspace. Add/Edit retains the same field identities and actions, aligns common field columns, positions ISBN and synopsis controls with their fields, restores the four original action icons, and uses a centered photo canvas with a compact metadata panel for disabled providers. The Add/Edit backdrop remains non-dismissing.

Actual mouse interaction on the isolated fixture verified clicking inside and outside Details, Close, Add/Edit backdrop protection, Cancel, nested discard confirmation and unsaved-input restoration. SQLite integrity passed. The rebuilt portable package contains the offline 800-copy fixture and launched successfully.

## v2.0.0 development - stationary desktop shell

A screen recording showed a two-pixel vertical shift of the BookLedger content while the native title bar stayed still. Native wheel testing reproduced the shift on the primary window, whose no-scroll flags had been reset by Dear PyGui's primary-window promotion. Reapplying the flags after promotion prevents wheel scrolling of the shell without restricting scrollable child controls.

Native wheel input on all nine pages left the sidebar and heading stationary. The Catalog grid still scrolled from 0 to 85 pixels; a collapsed sidebar at a 1,000 × 650 client size also remained stationary. Database integrity passed on the isolated 800-copy fixture.

## v2.0.0 development - Add/Edit Book field spacing

The intake form now uses a consistent 16-pixel gap between paired fields, with both columns aligned to the full-width input boundary. Choose Photo matches the Location and Price controls in width and horizontal position. The isolated 800-copy dialog smoke check verified both Add and Edit geometry, centered-dialog resize recovery, unsaved-input preservation and native close.

## v2.0.0 development - remaining migration phases

1. Main-page visual alignment, including responsive layout and compact controls: accepted in manual visual review on December 28, 2026.
2. Next: align and refine dialogs, Add/Edit Book windows, and other popups against the existing desktop design.
3. Perform end-to-end functional acceptance, including data integrity, intake, mobile pairing and transfer, and integrated-graphics testing.
4. Prepare release readiness: reconcile documentation, verification results and outstanding limitations.
5. Build and verify final Windows packages and release artifacts. Publication remains a separate decision.

Hosted CI now also runs the existing full Windows desktop and Flutter companion checks on pushes to the active migration branch. The `main` push and pull-request checks remain unchanged. This does not publish or package a release.

## v2.0.0 development - desktop visual acceptance refinements

The desktop shell, dashboard, Catalog, Inventory, Acquisitions, Sale History, Reports, Settings and About have been refined against the established ttkbootstrap layout. Navigation uses a single hit target with distinct active and hover icon treatments; dashboard and action styling, accent-aware Catalog titles, search icon and footer alignment have been restored. Catalog supports additional Genre, Condition, Location and Status sorting without changing copy identity. Card rendering now retains the actual grid position separately from label placement, correcting right-click targeting after sorting and scrolling. Copy context menus use a fixed size, dismiss on outside clicks and select the intended copy. Inventory and Sale History use one row selection, and Sale History opens details on double-click.

Reports use static charts with discrete bars, count labels and centered month navigation. Settings restores complete tab labels, compact lookup results, provider controls, credential statuses, disabled recovery and log states, the centered poster placeholder and equal preference panels. Assigned tags and the default location cannot be deleted through Preferences; renaming is inline and currency choices show code and symbol. The About guide restores bordered, icon-led shortcuts, highlighted notes, centered navigation and unboxed license links. Networking remains disabled when launched against an isolated test library.

Verification: 772 regression tests passed and two legacy Tk geometry tests were skipped due to Tcl/Tk initialization errors, with no failures. An isolated callback-suite rerun passed 108 tests and skipped two legacy Tk geometry tests. The Windows interaction check exercised all nine navigation pages, six Settings tabs, both themes and accent changes, Catalog sorts, top and scrolled context menus plus outside dismissal, Inventory row selection and menu, Sale History single selection and double-click details, all five static report views, protected tag state and inline rename/cancel. The 800-copy smoke check verified every physical copy identity and its grid position, Details/Edit and database integrity. Both rebuilt Windows packages launched successfully with the disposable 800-copy library, retain the original Android APK, and exclude Tkinter and ttkbootstrap from the packaged runtime. The database schema, services and Android source are unchanged. Further manual acceptance of dialogs, intake, button workflows, networking and target graphics hardware remains required.

## v2.0.0 development — 800-copy Catalog scalability

Implemented viewport-based Catalog rendering with native card reuse and bounded background cover decoding. A source benchmark against the previous performance-corrected commit used 800 disposable physical copies and 672 bibliographic records. First Catalog entry fell from 42.23 seconds to 0.98 seconds, repeated entry from 40.14 to 0.88 seconds, sorting from 6.87 to 0.23 seconds and wheel-step latency from 248 to 63 ms. The benchmark realized only 15–20 cards at its sampled positions, compared with 800 previously; native interaction sampled up to 25. The first and returned-top settled captures were pixel-identical. The previous implementation showed corrupt and blank viewport captures at distant scroll positions, while corrected settled captures displayed the expected cards.

Complete row traversal verified all 800 physical Copy IDs and loaded covers, with at most 20 native cards and zero callback errors. All 15 repeated 50-copy visual reference captures remained pixel-identical. Full pinned desktop regression passed 768 tests with one intermittent Tk initialization skip, which passed in isolation.

Cold scrollbar jumps still incur a visible loading interval and native event processing can take several hundred milliseconds. Review the [800-copy timing and native verification](TEST_REPORT.md#catalog-viewport-rendering-and-800-copy-stress-test) before replacement candidate preparation. Issue #11 remains open. The existing 50-copy frozen demo and rc1 assets remain historical to this source correction.

## v2.0.0 development — earlier pre-release performance correction

The 50-copy synthetic demo exposed substantial repeated thumbnail processing, card construction, eager Settings initialization, and delayed native Catalog scrollbar repaint. The source now caches bounded thumbnail pixels, reorders unchanged cards in place, constructs Settings tabs on demand, suppresses redundant Catalog scroll-region updates, and releases page-scoped references and status traces. Detailed timing and regression evidence are recorded in [TEST_REPORT.md](TEST_REPORT.md).

Performance acceptance is partial. In 20 matched navigation cycles, median repeated Catalog entry fell from 2,724 to 1,361 ms and repeated Settings entry from 1,832 to 1,029 ms. Median Catalog sorting fell from 2,736 to 197 ms over five trials. Native scrollbar dragging still sometimes shows the previous viewport until the next event pump. The recording's repeated image/text strips were not reproduced in direct screen captures. Issue #11 remains open for broader Catalog scaling and repaint investigation.

Final pinned desktop regression passed 766 tests with one intermittent Tk initialization skip, which passed individually. The 15 matching baseline and corrected settled Catalog captures were pixel-identical at 96 DPI.

The v2.0.0-rc1 packages are preserved as historical evidence. The corrected source requires owner review, hosted CI and a separately authorized replacement candidate before exact-package validation and release. v1.2.0 remains the latest published stable release.

## v2.0.0 release candidate — December 27, 2026

**Historical candidate checkpoint.** The desktop version is 2.0.0, Android version is 2.0.0+4, and database schema remains 14. All four candidate assets are staged locally under `dist/v2.0.0-rc1/` with verified SHA-256 values. The published v1.2.0 signing certificate matches the signed candidate. Fresh extraction of both exact Windows packages displayed the redesigned Dashboard and version 2.0.0, initialized an empty schema-14 library and closed normally.

Full pinned desktop regression: 764 passed, 2 skipped, 0 failed. Both skipped geometry cases passed individually. Provider diagnostics: 38 passed. Flutter: 169 passed, 21 existing analyzer infos, zero formatting changes. The [candidate report](docs/RELEASE_CANDIDATE_v2.0.0-rc1.md) records exact asset identities, toolchains and verification limits. [Draft release notes](docs/RELEASE_NOTES_v2.0.0.md) distinguish the desktop changes and the unchanged companion functionality.

Physical and frozen-package acceptance is pending for the intended replacement candidate. Issue #22 remains open for the positive native update after publication of a later eligible stable release.

## v2.0.0 development — Release-blocking corrections

Both release blockers identified during the readiness audit have been corrected and verified locally. Startup respects authoritative Trash membership, retains valid photo bytes and defers pending managed-file operations to existing recovery. Archive and database verification enforce the canonical copy identity and active/Trash association. A [developer-assisted recovery procedure](docs/TRASH_PHOTO_RECOVERY.md) was tested on disposable affected libraries and the two original affected audit archives, preserving original databases, both photographs and archive bytes. Pristine v1.2.0 backups remain restorable.

The provider diagnostic regressions now access the correct Tk resources, exercise the actual Settings application, use injected deadline outcomes and assert the existing Invalid response classification. Independent diagnostic run: **38 passed**. Full pinned desktop regression: **764 passed, 2 skipped, 0 failed**. The skips were intermittent Tk initialization in existing geometry tests, both of which passed separately in fresh processes. All 15 added storage tests passed.

The corrective commit `5ceb1478c22118427b9c8697fcc0fbc3cd785bcc` passed hosted CI run 19. The correction review was accepted, and version 2.0.0 candidate preparation is authorized. Physical package validation and publication remain pending. See [TEST_REPORT.md](TEST_REPORT.md) and the [release-readiness checklist](docs/RELEASE_CHECKLIST_v2.0.0.md).

## v2.0.0 development — Release readiness audit

**Original audit decision: not ready for release candidate preparation.** The desktop visual refinement was accepted by the owner. At clean baseline `7ab8218ed004309e97149f25a0df9c61284ce6fa`, both hosted CI jobs passed, and local full desktop regression passed with 732 tests and 19 skips in both the active and pinned dependency environments. The Android regression passed all 169 tests.

The audit established a data integrity blocker: startup legacy-photo canonicalization rewrites a correctly trashed copy's reference to the active photos directory, leaves the Trash entry and original trash photograph, prevents Undo Delete, and creates an inconsistency accepted by archive verification. This occurred on both the audit baseline source and the v1.2.0 tag. The provider diagnostic test fixture also incorrectly searches the Tcl library for Tk resources, masking stale and nondeterministic tests. The corrective work and verification requirements are in the [v2.0.0 release-readiness checklist](docs/RELEASE_CHECKLIST_v2.0.0.md), with detailed results in [TEST_REPORT.md](TEST_REPORT.md).

Versioning, packaging and publication remain pending.

## v2.0.0 development — Desktop visual refinement

Dashboard, Catalog and Inventory now share navy navigation, selectable accent colors and themed workspace surfaces. Dashboard shows the six existing counters in one row or two rows of three. The four quick actions sit above a gallery of the five most recently added physical copies. The acquisition summary shows copies added today, this week (Monday through Sunday), this month and this year in local time. Its four cards wrap into two rows on narrow displays. A single scroll area keeps the summary reachable on smaller displays. Catalog groups sorting with filters, places the permanent Copy ID beside the ordinal and uses a compact genre badge. The preview area and empty space below cards follow the active theme.

At 96 DPI, Catalog cards are 190 pixels wide with 166 by 249 pixel portrait previews and 12 pixels between cards. The grid uses the available canvas width after the scrollbar. Catalog thumbnails use a centered crop to fill the preview while preserving the photo's proportions. Stored photos, forms, Details and posters are unchanged. Long copy labels can stack above the permanent ID.

Catalog titles use 11-point bold type, authors use 9 points and genre badges, copy numbers and Copy IDs use 8 points. The title and author still allow two measured lines each. Dashboard statistics, Catalog cards and the three Acquisitions panels have rounded borders. The related actions and Catalog and Inventory filter controls use rounded native ttk styles.

Phase 3A extends the rounded native controls to Acquisitions, Sale History, Reports, Settings, About and Update. Sale History uses the Inventory table style and keeps voided rows struck through. Settings keeps all six tabs, with scrolling for taller forms. The offline guide and release notes follow the current theme. Update actions wrap onto additional rows when space is limited.

Reports keeps Inventory Summary and Inventory Valuation above one expandable chart. A vertical ribbon switches between Monthly Revenue and physical-copy counts by genre, format, condition or location. The selected view and month survive sidebar and theme changes. Long category lists use the page scrollbar.

Add Book and Edit Book open at their 960 by 700 minimum and allow enlargement. They separate Bibliographic Details and Physical Copy Details into rounded panels. Empty validation rows collapse, and Save Book, Refresh, Clear and Cancel have labeled icons below both panels. The preview fits the complete photograph above Metadata Status. Dashboard, Catalog and Inventory share a themed native copy menu. The disabled current-status menu command includes a (Current) indicator, including where Windows overrides native menu colors. Keyboard focus scrolls the active field or action into view. View Details keeps the cover, copy code, status and price beside the selectable record and sale history. Duplicate selection, description comparison, sale reversal, currency conversion and API help use the same palette. Application prompts use the active palette, including confirmation and typed purge prompts. File and folder pickers retain native controls.

Poster Setup groups template actions, the field palette and selected element controls around the existing canvas. ISBN Lookup Test uses the same themed fields, results and timing colors in Settings and the scrollable dialog.

The main window starts with the sidebar expanded and targets a 1280 by 850 client area within the Windows work area. The chevron beside the page title toggles the sidebar for the current session. The compact view retains the app icon, navigation tooltips and connection indicator. Dashboard counters and acquisition labels use larger type. Dashboard and Catalog share rounded genre badges. The Catalog and Inventory filter panels have rounded borders and their native dropdown lists follow the active theme.

Mobile App Setup reserves space for pairing feedback and pairs each of the five Android setup steps with a themed outline icon. About uses accent-colored headings and includes four shortcuts into the ten-page guide. Settings opens page 5. The license and third-party notices open on GitHub in the default browser. Update expands release notes above the action buttons.

The global search hint identifies title, author and permanent Copy ID searches. The hint appears when the field is empty and unfocused on pages that expose search. Settings, About and Update hide the search controls; Ctrl+F opens Catalog and focuses search. Navigation and appearance changes retain the query.

Settings uses internal accent-colored headings and responsive explanatory text. Acquisitions includes a Mobile App Setup shortcut. Preferences offers immediate Light and Dark appearance changes and five persistent accent presets (Teal, Blue, Purple, Amber and Rose). Legacy Clam and Flatly settings resolve to Light; missing or invalid accents resolve to Teal. Semantic status and genre colors remain independent. The owner accepted the desktop visual refinement. Higher physical DPI checks remain open for candidate validation.

The Catalog emphasizes each copy's cover, title, author, theme-compatible genre label, and active-record ordinal (`Copy X of Y`); price remains available in Inventory, details, sales, reports, and sorting. Ordinals are calculated from active copies attached to the same bibliographic record and stable local Copy IDs; search and filters do not alter the total, and Trash or pending storage operations are excluded. Inventory retains its native sortable Treeview, all columns and actions, prices, Copy IDs, and existing filters. No schema, migration, business-rule, Android, pairing, packaging, or release changes are part of this UI work. Automated results and native review limitations are recorded in [TEST_REPORT.md](TEST_REPORT.md).

The Phase 1 CI workflow and ttkbootstrap shell refresh remain in place. The latest published release remains v1.2.0; no application version has been changed.

## v1.2.0 stable release — November 21, 2026

BookLedger v1.2.0 was published as the latest stable release on November 21, 2026. Annotated tag `v1.2.0` targets `3561873822e41c30aaa5445aa37fdaac7a4382c6`; `main` and `origin/main` were at that commit during publication verification. The [GitHub Release](https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.2.0) contains the four approved assets, independently downloaded and verified against their SHA-256 values. The accepted rc1 artifacts were preserved unchanged through publication. At the November 21 post-release checkpoint, `dist/` was empty following intentional local build-artifact cleanup; candidate and final release packages were no longer staged locally. The published assets are unchanged. Visible-window verification of the corrected Windows ZIPs remains **SKIPPED**; physical acceptance limits remain in the [release checklist](docs/RELEASE_CHECKLIST_v1.2.0.md), [release notes](docs/RELEASE_NOTES_v1.2.0.md), and [candidate report](docs/RELEASE_CANDIDATE_v1.2.0-rc1.md). Exact asset identities and verification are recorded in [TEST_REPORT.md](TEST_REPORT.md).

## Update installation — November 21, 2026

Windows keeps verified downloads manual and now shows package-specific instructions that extract to a separate folder, replace only the Portable executable or the Fallback executable/runtime pair, and preserve library files. Android exposes **Install Update** only after the verified private APK is rechecked for its SHA-256, package ID, and higher version code. It uses Android's package installer with a temporary read-only FileProvider URI grant, per-source install permission guidance, explicit capture-loss confirmation, and post-return version confirmation. No automatic Windows installer, custom manifest-signing framework, silent Android install, or data cleanup was added. The published v1.1.0 release does not contain this updater; a newer production-signed native installation remains unverified.

Verification: Android full Flutter suite **169 passed**; focused update suites **43 passed**; debug APK build passed; Dart formatting checked 40 files with no changes. Flutter analysis exited 1 for **21 informational Material import deprecations**, with no warnings or errors. Focused desktop update tests: **37 passed, 1 Tcl/Tk skip**. Python compilation and `git diff --check` passed. The full desktop suite had **676 passed, 17 skipped, 1 failed** in the known minimum-size intake geometry assertion. No Android device tooling (`adb`) was available. Exact evidence and limitations are in [TEST_REPORT.md](TEST_REPORT.md).

At the time of this historical update-system record, the update installation changes were local. They were subsequently committed and pushed before the v1.2.0 readiness audit. Candidate preparation and publication are recorded separately above; this historical entry describes the state at the time and is not a current Git-status report.

## Update discovery and native UI — November 20–21, 2026 (historical record)

Native source-Windows and isolated debug-Android acceptance now covers light/dark links and dialogs, current v1.1.0 release information, network failures, retry/Back behavior and normal navigation. Native inspection found the Dashboard could hide the status row; the row now reserves its space before the workspace. Desktop **Visit GitHub** was added directly below About, with shared hyperlink styling and keyboard support. Final regressions: **652 desktop passed / 19 Tcl/Tk skipped / 0 failed**, **156 Flutter passed**, and a successful normal Android debug build. Analysis still exits 1 for **21 informational SDK deprecations**. The temporary Android acceptance package was removed after testing; the installed production app was preserved. Details and data-preservation limits are recorded in [TEST_REPORT.md](TEST_REPORT.md).

Earlier verification stabilization recorded **650 desktop tests passed / 18 Tcl/Tk skips / 0 failures**, **156 Flutter tests passed**, three consecutive camera/banner/Settings regression passes and a successful Android debug build with the targeted AGP **9.1.1** patch. Those geometry, camera fixture cleanup and banner decode corrections changed tests without changing production UI behavior at that stage. Native checks then identified the separate workspace/status layout defect corrected above. See [TEST_REPORT.md](TEST_REPORT.md) for exact commands and preserved earlier failures.

Local source changes implement explicit stable GitHub release checks for desktop and Android for [Issue #22](https://github.com/hectordoesgorug/BookLedger/issues/22). The desktop link sits beside the workspace status; Android's action follows Clear Data. Both show versions, release notes, errors and unsupported builds without automatic checking or data/settings changes. These changes are not in the published v1.1.0 binaries.

The previous design proposal for staged Windows activation and custom signed manifests has been superseded by the simpler manual Windows and Android system-installer workflow in [docs/UPDATE_SYSTEM.md](docs/UPDATE_SYSTEM.md). Historical download verification and UI outcomes remain in [TEST_REPORT.md](TEST_REPORT.md).

## v1.1.0 finalization — November 18, 2026

Accepted rc1 binaries are staged unchanged at `dist/v1.1.0/` with official filenames and SHA-256 manifest. Reported physical acceptance and the non-blocking automated geometry exception are recorded in TEST_REPORT.md. The reviewed documentation was committed and pushed before the annotated tag and stable GitHub Release were published. All four published downloads passed independent size/SHA-256 verification. No new application development or binary rebuild was performed.

BookLedger v1.0.0 was published on November 16, 2026 as a stable GitHub Release. Annotated tag `v1.0.0` points to `1224f3ec25b8a3715f3b6b4234ed2bf9f180bc5c`. The [Windows portable ZIP](https://github.com/hectordoesgorug/BookLedger/releases/download/v1.0.0/BookLedger-v1.0.0-Windows-x64-Portable.zip), [Android APK](https://github.com/hectordoesgorug/BookLedger/releases/download/v1.0.0/BookLedger-v1.0.0-Android.apk), and checksum manifest are published at the [release page](https://github.com/hectordoesgorug/BookLedger/releases/tag/v1.0.0); the November 16 report records all three assets as downloaded and verified. Latest reported physical validation: 15 PASS, 0 FAIL, 0 SKIPPED. Post-release maintenance and future enhancement planning are active; see the [release checklist](docs/RELEASE_CHECKLIST_v1.0.0.md) and [test report](TEST_REPORT.md).

## Android Issue #16 (November 17, 2026; implemented)

Implemented the fixed 2×2 intake actions, canvas identifier choices, automatic photograph readiness, photo-preserving Change/Retake, and next-book scanning after successful Bulk Queue. Transfer protocol and acknowledgment rules are unchanged. The implementation and subsequent control refinements are committed on `main`; they have not been published in a new release. Automated verification and device limitations are recorded in TEST_REPORT.md and the Android release-readiness audit.

Post-release Android issues #6, #5, #8, #19, and #16 are implemented in the current source. Their release readiness, including remaining live-transfer and production-upgrade checks, is assessed in [the November 17 Android audit](docs/ANDROID_RELEASE_READINESS_AUDIT.md).

## Implemented desktop milestones
- [x] Modular package structure
- [x] SQLite schema for bibliographic records, copies, sales, and metadata
- [x] Catalog service and core validation
- [x] ISBN check digit validation with override support
- [x] Photo compression service
- [x] Optional Google Books adapter
- [x] Main Tkinter shell and initial screens
- [x] Local backup archive with integrity verification
- [x] Cataloging specification and README
- [x] Backup restoration service and Settings UI
- [x] Windows launcher and development extra documented; pytest remains a development dependency
- [x] Close SQLite connections reliably after success and exceptions; verify backup creation and restoration on Windows
- [x] Add Book two-panel layout with independently scrolling form, photo preview, simulation status, and two-row actions
- [x] Field-specific validation messages below inputs with valid-value clearing and finite positive price validation
- [x] Initial BookLedger Mobile connection/scan UI simulation, retry rules, and timeout behavior; the implemented companion and transfer workflow is recorded below
- [x] Open Library primary metadata lookup with Google Books fallback and per-provider timeouts
- [x] Booktopia HTML provider activated after Open Library and Google Books; it follows matching ISBN search results and uses a canonical-redirected direct ISBN fallback on HTTP search errors, verifies product-page ISBN evidence, and merges supported missing metadata and descriptions without replacing earlier values
- [x] Archive.org Advanced Search provider added after Google Books and before Booktopia by default, with bounded candidate checks, per-provider ISBN Lookup Test support, and legacy provider-order preservation
- [x] Open Library no longer supplies Book Details/Synopsis from descriptions, notes, excerpts, or linked works while retaining supported bibliographic fields
- [x] Booktopia accepts an explicitly tab-linked Description panel or a matching schema.org Book description after rejecting known bibliographic notes and retailer boilerplate; generic meta descriptions and unassociated `itemprop="description"` are ignored
- [x] Service validation rejects non-finite or unrepresentable copy and sale prices and unapproved genres
- [x] Dashboard distinguishes all physical copies from distinct bibliographic records and status counts
- [x] Catalog photo-card grid and sortable Inventory table share copy records and ordered Genre, Condition, Location, Status filters
- [x] Sales view shows Date Sold and Price only; revenue summaries use retained sale history entries
- [x] Treeview double-click handlers reject destroyed/stale views and open the clicked Copy ID
- [x] Partial Open Library metadata is merged with Google Books fallback without replacing available values; forms preserve manual values and show missing optional data
- [x] Optional Google Books API key and connectivity test in Settings; key stored outside portable backups with its plain-text tradeoff documented
- [x] Canonical location registry with v1 data migration, add/rename propagation, safe deletion rules, and form/filter choices
- [x] Catalog double-click opens read-only selected-copy details; Inventory double-click retains selected-copy editing
- [x] Catalog and Inventory share an eight-option right-click menu, target the copy under the pointer, and disable its current status action
- [x] Status transition confirmation policy, automatic local-date sale capture, and sold-price locking implemented
- [x] Sold transitions append sale history; reversing status preserves recorded revenue, and re-selling creates another retained event
- [x] Sold copies have gray thumbnail tint/red SOLD label and sort after non-sold copies in Catalog and Inventory
- [x] Add/Edit use one Price field and no Status or Sale Details controls; status changes are context-menu only
- [x] Google Books API Settings entry shows config status and supports connectivity test without requiring a key
- [x] v1-to-v3 database migration preserves location and sale values while enabling multiple sale events per copy
- [x] Portable `data/` paths, root-level backups, legacy storage copy/verification, conflict detection, and recovery rename
- [x] Schema v4 migration adds Trash and durable storage-operation records while preserving copy identity and relationships
- [x] Canonical per-copy JPEG filenames and shared staged photo processing for desktop selection and incoming mobile photos
- [x] Copy-level Trash, LIFO restore, Clear Trash, explicit recovery retry, protected two-step Purge, and read-only storage verifier
- [x] Provider-derived title normalization with acronym and short-word handling; manual titles remain unchanged
- [x] Backup format minimally includes Trash photo files
- [x] Open Library synopsis candidates are excluded; Google Books scans matching volumes and later ISBN query variants for descriptions without accepting unrelated identifiers
- [x] Full suite after Booktopia integration: `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-booktopia-full-report-final-20261018` — 148 passed; the default pytest temp path is unavailable in this sandbox
- [x] Booktopia synopsis regression and full suite: 59 focused tests passed; full suite `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-booktopia-synopsis-full` — 149 passed, 1 Tk display test skipped because Tcl/Tk is incomplete
- [x] Latest synopsis policy run: focused provider tests 64 passed; full suite 155 passed with no skips; intake UI tests 18 passed with no skips; compileall and `git diff --check` passed
- [x] Booktopia error-response bodies are read within the existing size limit and accepted only for a canonical requested-ISBN product URL with matching page ISBN evidence and supported metadata; unverified/error-only bodies retain provider errors
- [x] If Booktopia's ISBN search returns an HTTP error without a verified product page, the provider makes one direct ISBN URL request and accepts data only after a same-site redirect to a canonical product URL with matching page ISBN evidence and supported metadata
- [x] Direct ISBN fallback regression and full suite: 36 Booktopia tests passed; `.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.pytest-tmp-direct-isbn-full-final2` — 160 passed, 1 skipped because Tcl/Tk is incomplete; compileall and `git diff --check` passed
- [ ] Test GUI manually on Windows (native Windows check pending; installed Tcl/Tk files are incomplete)

## Configurable metadata provider registry
- [x] Central registry for Open Library, Google Books, Archive.org, and Booktopia with implemented status and provider field support
- [x] Settings controls for enable/disable, functional drag-and-drop priority, and Restore Defaults
- [x] Versioned root `config.json`, per-user fallback for read-only roots, malformed-config preservation, and Purge persistence
- [x] Configured lookup order with field-level first-value-wins merge and completion at title, author, genre, publisher, and publication year; edition, format, synopsis, and page count remain optional
- [x] Focused tests: 91 passed; full suite: 170 passed, 2 Tk tests skipped because Tcl/Tk files are missing; compileall and `git diff --check` passed
- [ ] Native Tk UI runtime acceptance remains pending because the installed Tcl/Tk files are incomplete

## Poster creation
- [x] Poster Setup canvas with background upload, movable/resizable book fields, font-size control, and reusable sequential presets
- [x] Copy context menu exports a copy-specific PNG using normalized template coordinates, title shortening rules, current copy price, and replacement confirmation
- [x] Schema v8 stores template definitions; relative background paths support portable app assets and a managed-data fallback
- [x] Backups/restores include poster templates, managed backgrounds, and generated posters; Purge removes poster-owned files while preserving unrelated app assets
- [ ] Manual Windows visual inspection remains pending; this environment's Tk tests are skipped when Tcl/Tk is incomplete

## Mobile companion and transfer
- [x] Local-only desktop pairing/connection API, QR/manual pairing, DPAPI-protected desktop token, Android secure storage, DNS-SD/NSD discovery, and reconnection
- [x] Poco X6 Wi-Fi pairing, authentication, process restart persistence, desktop restart recovery, and Wi-Fi interruption recovery
- [x] Mobile ISBN choices (scan barcode, manual numeric entry, or no ISBN), UUID capture identity, single and batch transfer with per-capture acknowledgments and retry of unacknowledged captures
- [x] Desktop validates and atomically stages incoming JPEGs under `data/incoming/`; transfer retries are idempotent by capture UUID
- [x] Incoming captures remain outside ordinary inventory until cataloged through the existing Add Book form; saved copies retain the incoming UUID to recover safely after restart
- [x] Sequential cataloging, explicit discard, incomplete-batch recovery, and Add/Edit locking during active reception
- [ ] At the 2026-11-15 Milestone 5 run, physical end-to-end transfer/cataloging had not yet been performed; a subsequent November 16 report records successful Single/Bulk transfer and cataloging with the exact final assets (see [test report](TEST_REPORT.md)). Windows hotspot/mDNS, actual DHCP-change discovery, and native Tk form interaction remain unverified.

## Outstanding acceptance checks

- The 2026-11-15 Windows smoke check used a fresh extraction on the build machine. The reported November 16 final-asset session passed fresh extraction and launch without Python on a Windows 11 laptop; broader device coverage and device/build details were not supplied.
- The 2026-11-15 run did not include physical Android end-to-end transfer. The November 16 report records successful final-asset transfer and cataloging. Backup/persistence after restart and automatic reconnection after restart were skipped in the initial session and reported PASS in a subsequent round. The follow-up clarification does not specify whether those reruns used the exact final assets; see [test report](TEST_REPORT.md).
- Windows hotspot/mDNS discovery, actual DHCP-change discovery, and native Tk interaction remain unverified.
- Live metadata provider behavior can change; synthetic fixtures do not establish current provider responses or site markup.

## Post-release issue tracker

GitHub Issues is the primary tracker for development tasks, requirements, acceptance criteria, and issue status. `PROGRESS.md` remains the high-level roadmap and milestone history. Future implementation work should reference the relevant GitHub Issue. Close completed issues in GitHub, and update this file when changes warrant a milestone-level progress update. The following original backlog list retains completed entries for context.

1. [**Dynamic GUI Resizing**](https://github.com/hectordoesgorug/BookLedger/issues/1) (desktop): Adapt Catalog, Inventory, forms, Settings, About, Reports, and other major screens to window resizing. Preserve usable minimum dimensions, spacing, alignment, and appropriate reflow without indiscriminate font scaling.
2. [**Metadata Provider Reassessment**](https://github.com/hectordoesgorug/BookLedger/issues/2) (desktop metadata; open): Hardcover and Bigbook compatibility repairs are implemented and sampled live. Fresh provider settings enable Hardcover immediately ahead of Booktopia; Bigbook remains optional and disabled, and saved preferences are preserved. [ISBNdb, Goodreads, and WorldCat feasibility findings](docs/METADATA_PROVIDER_FEASIBILITY.md) await review and an agreed disposition before closing the expanded issue. OAuth remains a separate assessment.
3. [**Single-Instance Desktop Enforcement**](https://github.com/hectordoesgorug/BookLedger/issues/3) (desktop; implemented): Prevent simultaneous instances from using the same portable library and, where feasible, activate the existing window on a second launch. Consider safe locking, distinct library paths, and stale-lock recovery.
4. [**Mobile Photo Background Removal**](https://github.com/hectordoesgorug/BookLedger/issues/4) (Android): Investigate optional background removal for captured cover photos. Prefer offline processing where feasible and preserve original photos.
5. [**Single-Page Mobile Settings**](https://github.com/hectordoesgorug/BookLedger/issues/5) (Android; implemented): Consolidate companion settings into one organized, scrollable page while retaining existing behavior.
6. [**Remove Obsolete Test Secure Storage Button**](https://github.com/hectordoesgorug/BookLedger/issues/6) (Android; implemented): Determine whether the control serves a production purpose. If not, remove the testing UI while preserving production secure-storage behavior and tests.
7. [**Non-AI Book-Description Shortener**](https://github.com/hectordoesgorug/BookLedger/issues/7) (desktop metadata): Investigate deterministic shortening of overly long descriptions that preserves important information and uses no AI service.
8. [**Additional Mobile Camera Controls**](https://github.com/hectordoesgorug/BookLedger/issues/8) (Android; implemented): Consider flash/torch and zoom controls where the camera hardware and APIs support them. Preserve ISBN scanning and cover-photo capture behavior.
9. [**Bulk Metadata Download**](https://github.com/hectordoesgorug/BookLedger/issues/9) (desktop): Allow multiple desktop books to be captured or entered without waiting for each lookup, then retrieve and apply their metadata in a later batch. Mobile batch capture and transfer exist; desktop cataloging and lookup remain one book at a time.
10. [**Merge Libraries**](https://github.com/hectordoesgorug/BookLedger/issues/10) (desktop data management): Import a backup into an existing library with safe identity matching and review instead of replacing the active library. Preserve the local USB handover/backup model; restore currently replaces the active library and does not merge.

## Configurable Currency and SRP — Issue #20

Implemented in source; release and Git operations remain separate. Currency defaults to PHP, persists in SQLite with a configuration mirror, and supports the 20 validated Frankfurter codes. Users can change notation without changing numeric values or explicitly convert retained asking prices, sale history (including voided events), and SRPs with a dated rate, recovery backup, atomic database transaction, and conversion audit. Currency formatting uses the code and symbol with two decimals. Automated SRP remains unintegrated: Google Books list prices describe Google eBookstore availability and the bounded live ISBN checks were rate limited; no physical-edition list-price source was verified. November 20 verification: full suite **534 passed, 18 skipped**; focused currency/poster/app tests **97 passed, 1 skipped**; live Frankfurter pair response compatibility checked. See [test report](TEST_REPORT.md) for details and limits.
