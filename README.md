# Roamory

**Your memories, mapped.**

Roamory is a private, local-first Windows app that turns scattered photos and
videos into organized trips, interactive maps, and stories you can relive—without
modifying your originals.

The internal Python package and command names remain `phototrips` during the
brand migration so existing local databases and development workflows continue
to work safely.

```powershell
python -m phototrips scan "D:\Photos" --database phototrips.db
python -m phototrips generate-sample sample_library
python -m phototrips serve phototrips.db
python -m phototrips analyze phototrips.db
python -m phototrips infer-locations phototrips.db
phototrips-desktop --database phototrips.db
python -m unittest discover -s tests -v
```

ExifTool is preferred and is invoked once per scan in JSON batch mode. When it is unavailable, the scanner records basic filesystem metadata and reports the degraded extraction mode. Scanning never writes to source folders or media files.

The Phase 2 server binds to `127.0.0.1`, exposes no write endpoints, omits source paths from its API, creates thumbnails only in `.phototrips-cache/`, and makes no external map or tile requests.

`analyze` runs the Phase 3 deterministic proposal engine. It records hierarchical events, confidence, evidence, and asset assignments in SQLite; it never creates folders or changes media.

`infer-locations` adds Phase 4 proposals for GPS-less assets in a separate table. Original GPS and metadata remain unchanged.

The Phase 5 local review interface adds journey summaries, reversible rename and
exclude decisions, and a virtual folder preview. See
[`docs/phase-5-milestone.md`](docs/phase-5-milestone.md) for results and remaining
work.

Phase 6 adds an append-only, undoable review workbench for rename, exclude,
location correction, sibling merge, leaf split, and analysis-run comparison. See
[`docs/phase-6-milestone.md`](docs/phase-6-milestone.md).

Phase 7 adds photo-aware split previews, zero-network offline place search, and
event-level analysis diffs. See
[`docs/phase-7-milestone.md`](docs/phase-7-milestone.md).

Phase 8 adds the native Windows shell, per-user application storage, verified
database backups, logging, single-instance protection, and packaging scaffolding.
See [`docs/phase-8-milestone.md`](docs/phase-8-milestone.md).

Phase 9 makes the Windows build ready for real-library testing with a native
folder picker, read-only consent, incremental progress, and date-range trip
analysis. See [`docs/phase-9-milestone.md`](docs/phase-9-milestone.md).

Phases 10–12 add memory-first journey presentation, a realistic interactive
globe, worldwide offline place naming, and duration-aware destination splitting.
See [`docs/phase-12-destination-intelligence.md`](docs/phase-12-destination-intelligence.md)
and [`docs/market-and-product-research-2026.md`](docs/market-and-product-research-2026.md).
