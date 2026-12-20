# Changelog

Notable changes to the paired Power Apps skills. Both skills share the release version.

## [2.4] - 2026-12-20

### Added

- Generate shared theme and icon records and app-specific derived values as named `App.Formulas`, while keeping mutable defaults in `App.OnStart`.
- Emit separate `.Formulas.txt` and `.OnStart.txt` files and copy actions for new-app setup and guide-only builds.
- Validate startup sidecar pairing, copy-action parity, named formula definitions, and behavior boundaries.

### Changed

- Update both skills and their references for the two-block startup workflow while retaining `app_onstart` for existing single-block installs.

### Fixed

- Reject missing startup sidecars even without a setup guide, and prevent stale formula sidecars from affecting legacy single-block validation.
