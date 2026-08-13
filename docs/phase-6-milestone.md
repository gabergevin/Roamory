# Phase 6 milestone: undoable event review workbench

## Completed

- Added an append-only `review_operations` ledger. Original analysis events remain
  immutable and every active review operation can be undone.
- Added review operations for rename, exclude, manual country/region/city
  correction, sibling merge, and leaf-event split.
- Added validation that prevents cross-run edits, incompatible merges, and split
  boundaries outside an event.
- Materialized review operations into the journey view and virtual folder
  projection without changing source files or media metadata.
- Added analysis-run selection and side-by-side summary comparison.
- Added a Review History interface with operation status and one-click undo.
- Updated the event editor with merge, split, location, and exclusion controls.

## Data-safety model

Analysis output is immutable. Review decisions are stored as an ordered ledger
on top of that output. Undo marks an operation as inactive; it does not delete
history. Folder results are regenerated virtually and continue to report zero
filesystem changes.

Merge is restricted to events with the same parent and event type. Split is
restricted to leaf events and must use a time inside the event. These constraints
prevent ambiguous hierarchy rewrites in this phase.

## Europe 2025 verification

- Loaded the existing 1,990-asset Europe database.
- Switched between six recorded analysis runs.
- Compared runs 5 and 6: one journey and 13 materialized events in each.
- Opened the Prague review editor and verified its sibling merge choices,
  location fields, split boundary, and exclusion control.
- Confirmed the virtual projection still reports zero filesystem changes.
- Saved no test edits to the real backtest database.

## Automated verification

- 25 tests pass.
- New tests cover merge, undo, split, location correction, projection integration,
  and invalid merge rejection.
- JavaScript syntax validation passes.
- Browser console validation reports no warnings or errors.

## Remaining issues

- Manual location correction currently uses text fields. A map-assisted picker
  with a local/offline gazetteer is still needed.
- Run comparison summarizes counts; it does not yet match and visualize individual
  events that changed between runs.
- Split allocation uses capture time and does not yet offer a photo-by-photo
  boundary preview.
- Synthetic split events cannot be edited again until operation dependencies are
  modeled explicitly.
- The local web UI is not yet packaged as a native Windows application.

## Recommended next phase

Build a visual boundary editor: show the photos around a proposed split, add an
offline place search and map-assisted location picker, and produce event-level run
diffs. After those review workflows stabilize, package the core and interface as
a signed Windows desktop application with an installer and update strategy.
