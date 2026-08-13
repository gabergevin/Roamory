# Phase 13 milestone: clear navigation and explainable curation

## Outcome

- The product shell now uses the Roamory name and tagline.
- Navigation uses plain destinations: Trips, World Map, All Photos, Import Photos,
  Organize, and Change History.
- Trip galleries use a deterministic, local curation pass instead of evenly
  sampling every image without quality signals.

## Curation v1

The first curation pass suppresses exact duplicates, ignores standalone video
frames for the still gallery, penalizes screenshots, rewards useful metadata and
resolution, and selects winners from chronological buckets. This gives the story
coverage across the trip rather than allowing one dense photo burst to dominate.

The API identifies the method as `time-balanced-v1`. It does not claim to know
which memories are emotionally important. Persistent favorites, hidden items,
manual covers, city/day coverage, blur detection, and optional local vision are
the next increments.

## Safety and privacy

Selection reads indexed metadata only. It does not modify originals, contact a
network service, or generate new metadata beside source photos.

## Verification

- 40 automated tests pass, including three curation-specific tests.
- JavaScript syntax validation passes.
