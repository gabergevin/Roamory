# Phase 12 milestone: destination intelligence

## Implemented

- Highlights now mean travel outside Québec rather than merely high photo count.
- Laurentides has its own recurring-getaway category.
- Local Québec outings and uncertain proposals remain separately browseable.
- Long away episodes split into destination phases when at least two countries
  each contain seven observed days of stays.
- Short transit countries remain visible inside the nearest major phase.
- Globe trip selection now exposes named city stops and lets the user zoom to one.
- A market/product research report defines the next storytelling roadmap.

## Real-library result

- Europe 2025 remains one coherent 16-day four-country tour.
- The former Qatar/China/Laos/Thailand 37-day cluster becomes China and Thailand.
- Run 5 contains 92 proposals and preserves all prior runs.

## Limitations

- The seven-day threshold is an initial deterministic policy and needs more
  backtests. The UI should later expose alternative split suggestions.
- “Observed stay time” is derived from photo anchors, not continuous phone
  location history, and must be described accordingly.
- Satellite/terrain imagery is not bundled. A Google-Earth-like provider requires
  explicit licensing, network/privacy controls and likely an API key.
- City labels are available in the selected-trip panel; direct labels on the
  rotating globe need collision-aware rendering before general release.

## Safety

No originals were moved, renamed, deleted or edited. Analysis is versioned and
all mapping/geocoding in this phase remains local.
