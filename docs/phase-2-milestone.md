# Phase 2 milestone

Completed 2026-08-12.

## Delivered

- Unchanged media reuse across scan snapshots; changed files alone are rehashed/re-extracted.
- ExifTool calls bounded to 250 paths per subprocess by default.
- Read-only localhost timeline/map server with paginated assets.
- Lazy, hash-keyed JPEG thumbnail cache outside source folders; safe placeholders for unsupported/invalid media.
- API privacy boundary: no source paths and no write routes.
- Offline coordinate visualization with timeline/map navigation and responsive layout.
- Automated tests for incremental reuse, source immutability, SQLite handle closure, thumbnails, API privacy, GPS output, and static UI delivery.

## Verification

- Nine automated tests pass on Windows/Python 3.12.
- Two consecutive smoke scans process 4 assets then reuse all 4 unchanged assets.
- Browser validation covered timeline rendering, map switching, empty-GPS state, responsive layout, and console errors.

## Known limitations

- No installed ExifTool was available for an integration smoke test; adapter behavior is bounded but needs a real executable fixture.
- Cache invalidation uses path, byte size, and modification timestamp. A same-size content rewrite that preserves mtime would evade rescan; optional paranoid sampling is needed for higher assurance.
- Thumbnails are generated on request rather than through cancellable background jobs.
- Only the loaded timeline page is plotted; server-side marker aggregation is needed for large GPS libraries.
- The map has no geographic basemap yet by design.
- The API is bounded and the timeline paginated, but the 10,000-asset performance target has not yet received a reproducible benchmark run.

## Proposed Phase 3

Implement deterministic clustering on synthetic fixtures before expanding GUI editing: timestamp hardening, GPS burst aggregation, stays, trip boundaries, known-home behavior, regional merge, confidence/evidence records, and golden tests. Add a reviewed, vendored Leaflet map only where it helps inspect those proposed events.
