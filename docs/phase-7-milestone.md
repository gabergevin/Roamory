# Phase 7 milestone: visual boundaries, offline places, and event diffs

## Completed

- Added a photo-aware split-boundary API that returns nearby event assets in
  chronological order and classifies them before or after the proposed boundary.
- Added a visual split preview with color-coded thumbnails and side counts.
- Added offline place search backed by the built-in Montreal/Laurentides and
  Europe gazetteers plus the local reverse-geocode cache.
- Added Saint-Agathe-des-Monts, Mont-Tremblant, Saint-Sauveur, and Montreal to the
  offline place catalog.
- Added event-level analysis comparison using temporal overlap, event type, and
  country to match proposals across runs.
- Added changed-field reporting and added/removed/changed/unchanged event lists to
  the Review History interface.
- Corrected mojibake in the built-in Czech place labels.

## Europe 2025 verification

- A Prague boundary at 2025-04-04 12:00 displayed the 36 closest assets: 12
  before and 24 after within the returned preview window.
- Offline search resolved Saint-Agathe-des-Monts without a network request.
- Comparing experimental run 4 with stable run 6 reported 6 changed, 12 removed,
  0 added, and 7 unchanged events. The detailed list surfaced the earlier
  Mauthausen/Vienna and Karpacz/Kowary oscillation.
- Browser validation produced no warnings or errors.
- No review operation was saved to the real backtest database.
- Source photos and metadata remained untouched.

## Automated verification

- 28 tests pass.
- New coverage verifies offline Laurentides search, split partitioning, and
  event-level rename matching.
- JavaScript syntax validation passes.

## Remaining issues

- Split previews show the closest limited window, not every asset in a large
  event. The UI should make this sampling more explicit.
- The event matcher is deterministic but heuristic. Ambiguous many-to-one and
  one-to-many changes need richer split/merge diff semantics.
- Offline place coverage is intentionally small and should move to a licensed,
  updatable geographic dataset before release.
- The coordinate view remains an abstract plot rather than a full offline map.
- Native Windows packaging, code signing, crash recovery, and updater design are
  still outstanding.

## Recommended next phase

Begin the native Windows application shell while preserving the tested Python
core and local web interface. Establish packaging, application data locations,
single-instance behavior, crash-safe database backups, structured logging, and a
signed installer plan. Keep filesystem organization disabled until a separate
copy-plan validation and recovery phase is complete.
