# Deterministic trip proposal algorithm

Phase 3 version: `phase3-v1`.

## Inputs

The engine accepts chronological located assets with timestamp, latitude, longitude, and optional normalized country, region, and city. Metadata remains separate from inference. It also accepts configured known places.

Current Montréal prototype configuration:

- Home: approximate Montréal city centre, 30 km radius, suppress ordinary trip creation.
- Parents: approximate Saint-Agathe-des-Monts town centre, 18 km radius, region Laurentides, force meaningful away episodes to be trips.

These are coarse city/town zones, not private addresses. They must become user-editable settings before product use.

## Layer 1: known-place classification

Each GPS observation is tested against known-place radii using haversine distance. The nearest matching zone wins. A known place has higher confidence than a reverse-geocoded label because it expresses an explicit user semantic such as Home or Parents.

## Layer 2: burst anchors and chronological stays

Observations within 10 minutes and 250 metres are first collapsed into anchor bursts. Stay centroids weight each burst equally, preventing hundreds of photos at one venue from overwhelming a small number of travel observations.

Consecutive observations form a stay when:

- their gap is at most 30 hours; and
- both resolve to the same known place, or their normalized city/country match, or their distance is at most 35 km.

A stay records centroid, date range, assets, normalized locality, confidence, and evidence. This is intentionally deterministic. Later tuning must measure false joins/splits against fixtures rather than accumulating special cases.

Localities explicitly normalized to the preferred Laurentides region may merge within 75 km, including transitions between the configured Parents zone and nearby Laurentides towns.

## Layer 3: travel episodes

Home stays delimit travel. Consecutive non-Home stays become one travel episode. A library edge can also delimit an episode. The Parents zone is non-Home and explicitly forces a Laurentides trip even though it is recurrent and relatively close.

Home anchors, library edges, and no-photo gaps longer than seven days delimit travel episodes. The seven-day value is deliberately conservative and must be calibrated.

## Layer 4: hierarchy projection

The internal event hierarchy is independent from filesystem folders:

```text
travel_episode
├── country_segment (only for multi-country travel)
│   └── city_stay
└── city_stay (directly for a single-country trip)
```

Rules:

- Multiple countries: trip → country → city.
- One country with multiple meaningful cities: trip → city.
- One country and one principal city: trip only; avoid a redundant child.
- Laurentides forced destination: trip name is Laurentides; individual stays appear only when more than one exists.
- Travel legs are not folders in this phase.

## Confidence and evidence

Initial uncalibrated confidence values:

- 0.98: observation inside a user-configured known place.
- 0.94: consistent normalized city and country.
- 0.75: spatial-only stay without a resolved locality.

Trip confidence is the minimum of its stays. Evidence is stored as JSON at both event and asset-assignment levels. These numbers are ordering hints, not probabilities, until calibrated on representative libraries.

## Safety

Analysis only inserts proposal rows into SQLite. It contains no photo write, rename, move, copy, delete, or folder-generation operation.
