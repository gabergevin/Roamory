# Proposed MVP architecture

## Decision

Use a Python 3.12 modular core with SQLite, a CLI-first Phase 1, and a later PySide6 desktop shell. ExifTool is an external batch metadata engine, not an imported library. Keep the core independent of both the UI and any Immich integration.

The important adjustment to the specification is to avoid SQLAlchemy initially. Phase 1 uses Python's `sqlite3` directly: fewer dependencies, deterministic migrations, simpler packaging, and easier inspection. Introduce a migration tool or ORM only when schema evolution complexity warrants it.

## Component boundaries

```text
CLI / future PySide6 UI
        |
application services + cancellable jobs
        |
ingest -> metadata normalization -> hashing -> SQLite repositories
                                      |
          future: clustering / inference / naming / commit planner
        |
adapters: ExifTool, geocoder, thumbnails, Immich API, filesystem
```

Rules:

- Domain and application layers never import PySide6, Leaflet, ExifTool internals, or Immich types.
- Every derived value carries source, confidence, evidence, algorithm version, and manual-override state.
- Analysis opens source media read-only. Generated data goes to the app database/cache, never alongside originals by default.
- Filesystem commit is a future isolated component that consumes an immutable reviewed manifest.

## Phase 1 implemented slice

1. Deterministic recursive discovery of an explicit source directory.
2. Extension allowlist; unsupported paths recorded, not rejected silently.
3. One ExifTool JSON invocation for the discovered batch when available.
4. Basic filesystem fallback when ExifTool is absent, clearly reported as degraded.
5. Streaming SHA-256; exact duplicate statistics without deleting anything.
6. Timestamp normalization with source/confidence and raw metadata retention.
7. Transactional SQLite scan, assets, unsupported-file records, and indexes.
8. JSON summary: counts, GPS coverage, date range, cameras, metadata quality, unsupported files, exact duplicates.
9. Synthetic fixture generator and source-integrity tests.

## Phase 1 limitations and planned hardening

- Current scans are append-only snapshots; incremental identity and resume checkpoints come next before production-scale libraries.
- ExifTool executable discovery/version capture and Windows distribution require licensing/packaging review.
- The fallback intentionally does not parse image bytes. It provides inventory/hash/date-from-filename only.
- SHA-256 runs before a persistent unchanged-file cache exists, so repeated scans rehash.
- Perceptual hashes, Live Photo grouping, robust timezone parsing, video precedence breadth, filesystem creation time, and clock-anomaly detection remain Phase 1 follow-ups or Phase 3 prerequisites.
- A single ExifTool command may exceed Windows command-line limits for large libraries. Production batching should use `-stay_open`/argument files with bounded chunks while preserving one logical batch session.

## Data safety

Phase 1 contains no rename, move, delete, metadata-write, or destination organizer functions. Tests snapshot source size, modification time, and SHA-256 before and after a scan. Development uses generated `sample_library/` data only.

## Phase 2 implementation

The completed Phase 2 validation shell adds:

- cache-backed incremental rescans keyed by path, size, modification time, and extraction engine;
- bounded ExifTool batches to avoid Windows command-line limits;
- a thumbnail cache outside source folders;
- a localhost-only, GET-only API that omits source paths;
- paginated timeline rendering, lazy thumbnails, and asset inspection;
- an offline GPS coordinate plot synchronized with asset details.

The map deliberately uses an offline coordinate plot instead of Leaflet tiles in this phase. This validates timeline/map interaction without transmitting precise locations or introducing tile-provider availability into tests. Phase 3 should vendor a reviewed Leaflet build and add a provider abstraction with attribution, offline behavior, and explicit network disclosure.

Background cancellation, full map-point pagination/clustering, file-watch invalidation, and resumable mid-scan checkpoints remain open. The current cache is performance state rather than canonical user data and can be rebuilt.

## Phase 3 implementation

Deterministic clustering lives in a UI-independent domain module. Located assets become chronological stays and non-Home stays become hierarchical travel episodes. The database stores versioned analysis runs rather than overwriting previous proposals. Montréal and Laurentides semantics are configuration inputs, not hard-coded branching logic inside the algorithm. See `algorithm.md` and `phase-3-milestone.md`.
