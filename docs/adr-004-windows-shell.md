# ADR-004: Windows desktop shell

Status: accepted for development; production distribution remains conditional
on final dependency and installer review.

## Decision

Use pywebview with the Edge WebView2 backend as a thin native Windows shell over
PhotoTrips' loopback-only HTTP application. Build a one-folder executable with
PyInstaller. Evaluate Inno Setup as a per-user installer, but do not treat it as
approved for commercial production until its licensing decision is complete.

## Rationale

- Reuses the tested review UI and Python analysis core.
- WebView2 is maintained and security-updated independently in Evergreen mode.
- pywebview is BSD-3-Clause and does not bundle another browser engine.
- PyInstaller explicitly permits proprietary bundles through its bootloader
  exception.
- The one-folder build is easier to inspect, sign, update, and diagnose than a
  self-extracting one-file executable.

## Rejected for now

- A custom C#/WinUI shell would increase implementation and interop surface
  before the product workflows are stable.
- Electron would duplicate a large browser runtime.
- Qt bindings introduce a larger framework and more complicated commercial
  licensing choices.
- A fixed WebView2 runtime would increase package size and put browser patching
  responsibility on PhotoTrips.

## Operational constraints

- Bind the web server only to `127.0.0.1` and choose an ephemeral port.
- Run one PhotoTrips process per Windows user.
- Store state under `%LOCALAPPDATA%\PhotoTrips`, never beside source photos.
- Create and integrity-check a SQLite backup before opening the desktop session.
- Retain seven backups and five rotated log files.
- Keep file organization and deletion unavailable.
