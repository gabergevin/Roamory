# Phase 8 milestone: Windows desktop foundation

## Completed

- Added a native Windows window using pywebview and Edge WebView2.
- Added per-user application paths under `%LOCALAPPDATA%\PhotoTrips` for the
  database, thumbnail cache, WebView profile, backups, logs, and instance lock.
- Added a cross-process single-instance guard.
- Added rotating structured application logs.
- Added startup SQLite backups using SQLite's backup API, integrity validation,
  and seven-backup retention.
- Added clean local-server lifecycle management around the desktop window.
- Added PyInstaller one-folder packaging and an Inno Setup evaluation script.
- Built and launched the first Windows executable against the Europe 2025
  database.

## Verification

- 31 automated tests pass.
- Python compilation passes.
- PyInstaller 6.22.0 produced `dist/PhotoTrips/PhotoTrips.exe` successfully.
- The packaged application remained running with WebView2, created a verified
  database backup, and recorded its loopback server startup in the application
  log.
- The smoke test used an isolated workspace data directory.
- Source photos and metadata were not modified.

## Packaging and licensing position

pywebview is a BSD-3-Clause dependency candidate. PyInstaller permits commercial
bundles through its bootloader exception. Evergreen WebView2 is preferred over a
fixed runtime. Inno Setup remains an installer candidate only; upstream now asks
commercial users to purchase a commercial license, so this decision must be made
before production installer builds.

The exact evaluated dependency inventory is in
`packaging/THIRD_PARTY-NOTICES.md`. Unresolved transitive-license metadata blocks
a commercial release but does not block local development.

## Remaining issues

- The executable has no final icon, version resource, publisher identity, or
  digital signature.
- There is no first-run library picker or migration flow from a development
  database into the per-user application database.
- Forced process termination cannot log a clean shutdown, though SQLite remains
  protected by its own transactional behavior and the startup backup.
- Backup restore is not yet exposed in the UI.
- Windows crash reporting, update feeds, installer signing, and release CI remain
  unimplemented.
- Exact production dependencies and their complete notice texts are not locked.

## Recommended next phase

Build the first-run and recovery experience: library selection with explicit
read-only consent, database import/migration, backup listing and restore, startup
health checks, and a diagnostic export that excludes photo paths by default.
Then add branded Windows resources and a signed release pipeline.
