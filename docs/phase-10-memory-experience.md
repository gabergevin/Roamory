# Phase 10 milestone: memory-first journeys

## Outcome

PhotoTrips now presents detected travel as a personal memory library instead of
a flat diagnostic list. This phase remains entirely virtual and read-only.

## Real-library product audit

The first full analysis produced 91 candidate journeys from 8,715 GPS-located
assets. The result contains very different kinds of memories: major multi-week
international travel, recurring Laurentides visits, day trips, and weak
one-photo geographic observations. Showing all of them with equal visual weight
made the correct data feel noisy and reduced trust.

The interface now classifies the presentation (without altering analysis data):

- **Highlights**: 25+ linked assets or at least three calendar days.
- **Getaways**: smaller but coherent trips.
- **Needs review**: one/two-asset events or unnamed coordinate-only places.
- **All trips**: the complete, unfiltered analysis.

These are browsing tiers, not claims of factual importance. The user can always
see and correct every proposal.

## Added experience

- Year and place filtering for large lifetime libraries.
- Multi-photo covers sampled across each journey rather than always taking the
  first file.
- Immersive memory detail with duration, asset count, reconstructed stops,
  evidence, and shortcuts to review or map.
- Offline world map using event centroids and chronological route hints.
- Map selection card with a direct “Relive this trip” action.
- API-provided representative galleries and event centroids with no source paths.

## Devil's-advocate findings still open

- Coordinate-only names must be replaced by broader offline geocoding coverage
  or an explicitly enabled, cached reverse-geocoding provider.
- “Importance” cannot be reliably inferred from asset count alone; user favorites
  and cover selection should become persistent preferences.
- Repeated Laurentides visits need a dedicated recurring-place collection rather
  than crowding international journeys.
- A true globe with geographic coastlines, zoom, clustering, and accessible
  keyboard interaction should follow after a permissively licensed map component
  is selected and recorded in the license register.
- Best-photo ranking, video playback, day-by-day storytelling, and missing-GPS
  inclusion are the next major memory-quality improvements.

## Verification

- JavaScript syntax validation.
- 34 automated tests, including event gallery and centroid privacy coverage.
- No copy, move, rename, deletion, or metadata-write functionality was enabled.
