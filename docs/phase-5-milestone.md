# Phase 5 milestone: resilient analysis and review UI

## Completed

- Added cache-assisted, checkpointed library scanning. An interrupted scan remains
  marked incomplete; the next scan starts cleanly and reuses already extracted
  metadata.
- Added exact-duplicate and Live Photo grouping without changing source files.
- Added per-camera clock diagnostics and persisted their results for review.
- Added reversible event corrections for confirmed names and exclusions.
- Added a dry-run folder projection that reports zero filesystem changes.
- Added analysis-run history to the local API.
- Rebuilt the local review UI with a polished, Apple-inspired visual system,
  journey overview, country/city summaries, event editing, and folder preview.
- Re-ran the Europe 2025 backtest against the real library in read-only mode.

## Europe 2025 result

- 1,990 assets scanned
- 1,026 images and 964 videos
- 1,831 assets with original GPS
- 923 Live Photo groups
- 0 exact-duplicate groups
- 0 filesystem changes

The current folder projection is headed by:

`2025-04-03 to 2025-04-18 - Europe 2025`

It then groups the trip by country and city. The repeated Prague segments remain
separate because they represent distinct portions of the route.

## Safety properties

- Source photos and videos are opened read-only.
- Review changes are stored in PhotoTrips' database, not in media metadata.
- Folder projection is virtual and dry-run only.
- No copy, move, rename, or delete operation is available in this phase.

## Known limitations

- Review supports rename and exclude today. Merge, split, and manual location
  correction still require an explicit event-editing model before they can be
  implemented safely.
- Run history is exposed, but the UI does not yet provide a side-by-side run
  comparison screen.
- Clock diagnostics measure proximity to nearby GPS observations. They do not
  yet apply automatic clock corrections.
- Filename-stem Live Photo matching is a fallback when the Apple content
  identifier is absent and needs more validation across other libraries.
- Assets without trustworthy capture metadata can inherit filesystem dates;
  these should be represented as unknown rather than allowed to stretch a trip.
- The interface is currently a local web application. Native Windows packaging
  and shell integration remain future work.

## Verification

- 21 automated tests pass.
- The local interface was exercised in-browser with no console errors.
- The Europe 2025 rescan reused all 1,990 cached metadata records.

## Recommended next phase

Build the event review workbench: merge and split operations, map-assisted manual
location correction, side-by-side analysis comparison, and an explicit undo
history. Keep all operations database-only and regenerate the virtual projection
after every edit. Once that model is proven, begin a native Windows shell around
the stable core.
