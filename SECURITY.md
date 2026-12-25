# Security policy

## Supported versions

BookLedger v1.2.0 is the latest published stable release. Security fixes are intended for the latest stable version; older releases have no ongoing support commitment. Development toward v2.0.0 is unreleased.

## Reporting a vulnerability

Email [rom.areola@gmail.com](mailto:rom.areola@gmail.com) to report a suspected vulnerability privately. GitHub private vulnerability reporting is currently disabled for this repository.

Do not publish exploit details in public issues before a private reporting route and disclosure plan have been agreed. Include:

- The affected BookLedger version, package, and operating system.
- Reproduction steps and the observed behavior.
- Expected behavior and the potential security impact.
- Relevant logs or screenshots with credentials, pairing tokens, personal records, and other sensitive data removed.

Use disposable data when reproducing an issue. Do not send a production database, backup, signing key, or working exploit containing credentials. Reports will be reviewed as maintainer availability permits; there is no fixed response or resolution deadline. Coordinate public disclosure privately so users can receive a fix or mitigation first.

## Security boundaries and limitations

- The desktop library and managed files are local. Protect them with operating-system account permissions and appropriate device security.
- Desktop–Android pairing and capture transfer use token-authenticated, **unencrypted local HTTP**. Use a trusted local network; tokens do not encrypt transferred photos or metadata. Android secure storage and Windows DPAPI protect stored pairing credentials, not network traffic.
- Backups are **not encrypted** and can contain library data, photos, settings, and provider credentials. Provider credentials in local configuration are also plaintext. Protect those files and any shared copies.
- Pending Android capture queues are session-only and can be lost when the process stops. Send captures before closing or updating the app.
- Update downloads use HTTPS and release SHA-256 checksums. Checksums from the same GitHub release are not an independent publisher signature. Windows replacement remains manual; Android's system installer checks signing compatibility and requests user approval.

See the [Privacy Notice](docs/PRIVACY_NOTICE.md) and [update guide](docs/UPDATE_SYSTEM.md) for the current data and installation behavior.
