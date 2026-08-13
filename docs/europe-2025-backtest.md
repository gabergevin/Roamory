# Europe 2025 read-only backtest

Run date: 2026-08-12. Source: the user-authorized `Europe 2025` folder. All generated state is under workspace `backtest/`, which is gitignored. No source file was written, renamed, moved, or deleted.

## Corpus

- 1,990 media files, approximately 9.7 GB.
- Flat source folder; no existing country/city subfolders were available as labels.
- JPEG, HEIC, MOV, MP4, and PNG, including many Live Photo pairs.
- Capture range: 2025-04-03 through 2025-04-18.
- Original GPS: 1,831 assets (92.0%).
- Missing original GPS: 159 assets.
- ExifTool 13.59 portable, workspace-local; archive SHA-256 `44B512B25AF500724BA579D0A53C8FC5851628B692DD5E5D94AE4A15C2CBA9EC`.

## Technical findings

1. The emoji in the parent path broke ordinary ExifTool Windows path arguments. The production adapter now uses UTF-8 argument files and `filename=UTF8`.
2. The first complete scan took roughly 142 seconds, dominated by SHA-256 over 9.7 GB. The scan database was valid even though the legacy terminal failed to print the emoji path; CLI output now forces UTF-8.
3. Scan writes occur after hashing, so an interrupted first scan cannot resume partial work. Checkpointed ingestion remains a reliability priority.
4. Metadata mixes offset-aware phone timestamps with floating camera timestamps. Missing-GPS inference compares local wall-clock time and records this limitation instead of silently treating floating values as UTC.

## Proposed hierarchy

```text
2025-04-03 to 2025-04-18 - Europe 2025
├── Czechia
│   ├── Prague
│   ├── Český Krumlov
│   ├── Hřensko
│   └── Prague (return stay; folder projection may merge it)
├── Austria
│   ├── Kronstorf
│   └── Vienna
├── Hungary
│   └── Budapest
└── Poland
    └── Kowary
```

The first pass used a small local backtest gazetteer. After explicit user approval, nine rounded stay centroids were sent to Nominatim and cached; no photo, filename, or individual asset coordinate was transmitted. Nominatim confirmed all four countries and most cities, while correcting the Austrian centroid from Mauthausen to Kronstorf and the Polish centroid from Karpacz to Kowary. The label “Europe 2025” comes from the authorized source-folder context; the deterministic engine itself currently names the root from its countries.

The nine cached labels were: Prague, Český Krumlov, Kronstorf, Vienna, Budapest, Kowary, Budapest, Hřensko, and Prague. A repeat resolution uses zero network requests.

Integration must happen after spatial stay detection. An experimental analysis that applied cached stay labels to individual assets created artificial boundary oscillation; versioned analysis run 4 preserves that failed result for comparison. Run 5 clusters raw GPS first and names completed stays, producing the stable hierarchy above.

A single Budapest observation after Poland was classified as a travel leg and is retained internally but omitted from the folder hierarchy. Repeated Prague stays remain distinct internally; the future folder projector can merge them into one Prague folder while preserving date segments.

## Missing-GPS results

- 118 assets inferred by interpolation between geographically compatible original-GPS anchors, confidence 0.95.
- 33 assets inferred from the nearest temporal original-GPS anchor, confidence 0.82.
- 8 assets unresolved.
- Original GPS is never overwritten; inferred coordinates and evidence live in a separate SQLite table.

## Interpretation

The corpus validates the proposed conditional hierarchy: a multi-country trip benefits from country folders and city subdivisions. It also validates why travel legs, repeated-city stays, Live Photo pairs, mixed timezone metadata, and resumable hashing need explicit product behavior.

The local gazetteer is a backtest fixture only. Production must use a provider-neutral reverse-geocode cache with attribution, privacy disclosure, rate limiting, and offline fallback before arbitrary libraries can receive reliable names.
