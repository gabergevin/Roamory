# Phase 3 milestone

Completed 2026-08-12.

## Delivered

- Original deterministic clustering module with haversine distance and chronological stay grouping.
- Dense GPS burst aggregation so high-volume venues do not dominate stay centroids.
- Configured Montréal Home semantics and forced Laurentides/Parents trip semantics.
- Hierarchical travel episodes with conditional country and city levels.
- Confidence and human-readable evidence for stays, events, and asset assignments.
- Versioned SQLite analysis runs, hierarchical events, and foreign-key-protected assignments.
- `phototrips analyze DATABASE` JSON/SQLite workflow.
- Golden fixtures for Home-only, Laurentides, single-country multi-city, and multi-country travel.
- Preferred-region merging for Val-David, Saint-Sauveur, and the configured Parents zone, plus conservative long-gap splitting.

## Verification

- Sixteen automated tests pass on Windows/Python 3.12.
- Golden expectations produce:
  - Montréal → Laurentides → Montréal: one Laurentides trip.
  - Montréal → Madrid → Barcelona → Montréal: one Spain trip with direct city stays.
  - Montréal → Madrid → Kraków → Warsaw → Montréal: one Spain & Poland trip with country segments and city stays.
- SQLite rejects assignments to nonexistent assets and persists evidence for valid assignments.
- CLI smoke analysis on a GPS-free scan produces zero trips without fabricating locations.

## Limitations and risks

- No reverse-geocoding phase exists yet, so arbitrary GPS points lack country/city names unless normalization supplied them. Known Montréal and Saint-Agathe zones still work.
- Home observations and seven-day no-photo gaps provide the current trip boundaries. Travel legs, returns without photos, and overlapping outings need additional logic.
- Stay thresholds are starting heuristics, not calibrated values.
- The algorithm does not yet detect suspicious camera clocks, infer missing GPS, or distinguish a venue event inside Montréal.
- Event hierarchy is proposed data only; review UI and folder projection remain future phases.

## Proposed next step

Before missing-GPS inference, harden Phase 3 with anchor burst aggregation, reverse-geocode cache/provider abstraction, long-gap and distance boundary evidence, regional merging fixtures, analysis replacement/version comparison, and a read-only Events view. Then begin Phase 4 temporal GPS inference with explicit provenance.
