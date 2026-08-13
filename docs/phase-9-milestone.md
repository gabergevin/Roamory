# Phase 9 milestone: test-ready library onboarding

## Completed

- Added a native Windows folder picker and a first-run Add Photos screen.
- Added explicit read-only consent before indexing can begin.
- Added background recursive indexing with live discovery, cache-check, metadata,
  fingerprint, and completion progress.
- Changed ingestion to process ExifTool results in bounded batches and checkpoint
  every 25 new assets.
- Added incremental rescans: unchanged files reuse cached metadata and hashes.
- Added trustworthy capture-date bounds to the library summary.
- Added inclusive From/To trip-window selection. Analysis uses cached indexed
  metadata and does not rescan the source folder.
- Bundled the portable ExifTool evaluation runtime into the Windows test build so
  phone metadata, GPS, Live Photos, HEIC, and video dates can be evaluated.
- Preserved the rule that source photos are never written, renamed, moved, or
  deleted.

## Verification

- 32 automated tests pass.
- The complete web onboarding workflow was exercised with a synthetic folder:
  recursive discovery, progress polling, completed index, and date-range analysis.
- Empty-database visual QA opens directly to Add Photos with no browser errors.
- The packaged application starts with a new per-user database and detects the
  bundled ExifTool executable.
- Europe 2025 remains available as the existing real-photo backtest.

## Full-root baseline and performance logging

The authorized `Gabriel 🎧` root was measured read-only on 2026-08-12:

- 10,659 total files
- 10,655 supported media files
- 80.31 GiB total; 80.27 GiB supported media
- 13 subfolders

The Add Photos screen now displays elapsed wall-clock time, processed and total
GiB, file counts, and effective MiB/s during indexing. At completion it retains a
first-pass summary with total assets, size, duration, reused/new counts, and GPS
coverage.

The desktop application also writes a durable completion or failure record to:

`%LOCALAPPDATA%\PhotoTrips\logs\phototrips.log`

The completion line includes the selected local source, assets, GiB, elapsed
seconds, reused count, processed count, metadata engine, and GPS percentage. The
log stays on the computer and is not transmitted.

## Test build

Run `dist-ready/PhotoTrips/PhotoTrips.exe`. On first launch:

1. Open **Add photos**.
2. Choose one stable root folder that will continue receiving phone imports.
3. Confirm the read-only statement.
4. Build the index and leave PhotoTrips open until it reports **Index ready**.
5. Select an inclusive From/To range and choose **Find trips**.

For the current library, a sensible root is the `Gabriel 🎧` folder rather than
an individual trip subfolder. That lets future phone imports be discovered by
running **Build or update index** again. Unchanged files are reused.

## Scaling guidance for the additional 150GB

The first index must read and hash every supported file, so it may take hours and
will generate substantial sequential disk I/O. It does not need to load image
pixels into memory. Later updates still enumerate the root, but only new or
changed files are re-extracted and re-hashed.

Date filtering intentionally happens after indexing. Filesystem dates are not
reliable enough to prefilter iPhone imports safely; capture time can live only in
EXIF/QuickTime metadata. Once indexed, many different date windows can be tested
quickly without rereading the photo files.

## Known limitations before a 150GB production import

- There is no pause button. Closing during indexing is safe, and completed
  25-asset checkpoints remain reusable, but the next run begins a new scan record.
- Only the latest selected root is presented as the active library. Choose a
  common parent folder instead of several unrelated roots.
- Free-space estimation and low-disk warnings are not implemented yet.
- The thumbnail cache can grow and has no UI size control yet.
- ExifTool distribution is approved only for this local evaluation build; its
  exact distribution obligations still require final commercial review.
- Physical folder creation remains disabled.

## Next phase

After the user validates the workflow on existing computer photos, add pause and
resume semantics, disk-space forecasting, cache controls, multi-root libraries,
and a recovery screen before indexing the full additional phone archive.
