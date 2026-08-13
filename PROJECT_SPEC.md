# PhotoTrips — Project Specification

> Working title. Local-first photo organizer that automatically reconstructs trips, outings, and events from an unorganized folder of photos and videos.

## 0. Product vision

PhotoTrips takes a large, messy folder containing photos and videos from phones, digital cameras, exports, messaging apps, etc., and turns it into an understandable timeline of **places, trips, outings, and events**.

The core product promise:

> **Drop your camera roll. Get your life organized into events.**

The application must:
- work primarily/local-first on Windows;
- never modify originals during analysis;
- use metadata first, not AI first;
- detect coherent time/location clusters;
- infer likely location for files with missing GPS when evidence is strong;
- show the result visually on a timeline and map;
- let the user merge, split, rename, correct, or exclude clusters;
- only copy/move files after explicit review;
- preserve the possibility of becoming a commercial product later.

---

# 1. Primary user workflow

## Input

User selects one or more source folders, for example:

```text
D:\Photo Import\
```

The folder can contain:
- JPEG / JPG
- HEIC / HEIF
- PNG
- GIF
- RAW formats when supported
- MOV / MP4
- Live Photo pairs
- camera-generated files
- exported iPhone photos
- photos imported from digital cameras
- screenshots
- files without EXIF/GPS
- duplicates

The application recursively scans all supported media.

## Analysis

The app:

1. inventories files;
2. computes stable IDs/hashes;
3. extracts metadata;
4. normalizes timestamps;
5. extracts GPS when available;
6. reverse-geocodes GPS coordinates;
7. identifies duplicate/paired assets;
8. estimates location for files without GPS;
9. detects stays/trips/events using temporal + geographical clustering;
10. calculates confidence scores;
11. displays a proposed organization.

## Review

Example:

```text
Detected events

✓ Montréal
  Jul 02 → Jul 17
  1,284 assets

✓ Laurentides
  Jul 18 → Jul 21
  483 assets
  Sainte-Agathe / Val-David / Saint-Sauveur

✓ Montréal
  Jul 22 → Sep 07
  3,927 assets

✓ Madrid, Spain
  Sep 08 → Sep 11
  623 assets

✓ Kraków, Poland
  Sep 11 → Sep 14
  417 assets

⚠ Unknown
  Sep 15
  12 assets
```

The user can:
- rename an event;
- merge events;
- split an event;
- drag photos from one event to another;
- assign a location manually;
- mark a group as “not an event”;
- save a place such as Home / Parents / Cottage;
- choose city / region / country naming;
- exclude screenshots or other media types.

## Commit

No filesystem changes happen until the user clicks **Organize**.

Supported commit modes:

### Copy mode — default / safest

```text
Source remains unchanged.
Organized copies are created in destination.
```

### Move mode

Only available after warning + dry-run summary.

### Virtual mode

Do not move anything.
Maintain organization only inside PhotoTrips / database.

---

# 2. Non-negotiable principles

## 2.1 Local-first

Photo bytes must remain local by default.

No cloud AI dependency is required for MVP.

External services may only receive minimal non-sensitive data when needed, e.g. GPS coordinates for reverse geocoding, and must be clearly disclosed/configurable.

## 2.2 Originals are sacred

Analysis is read-only.

Never:
- overwrite originals;
- rewrite EXIF during MVP;
- rename/move before explicit commit;
- delete automatically.

Every commit operation must generate:
- a dry-run manifest;
- an operation log;
- enough information to undo moves/renames when possible.

## 2.3 Explainability

Every inferred assignment must have provenance.

Example:

```json
{
  "asset": "IMG_4821.JPG",
  "event": "Madrid",
  "confidence": 0.93,
  "evidence": [
    "capture_time between two Madrid GPS photos",
    "nearest GPS photo: 3m12s before",
    "next GPS photo: 1m08s after",
    "same camera/device session"
  ]
}
```

Never silently claim an AI/inferred value is factual metadata.

## 2.4 Deterministic first, AI second

MVP must work well with:
- timestamp;
- GPS;
- spatial distance;
- temporal distance;
- reverse geocoding;
- known places;
- neighboring evidence.

AI is an enrichment layer, not the foundation.

---

# 3. Recommended architecture

Prefer a modular architecture so components can later be swapped.

```text
phototrips/
├── apps/
│   └── desktop/
├── src/
│   ├── ingest/
│   ├── metadata/
│   ├── geocoding/
│   ├── inference/
│   ├── clustering/
│   ├── naming/
│   ├── vision/
│   ├── events/
│   ├── filesystem/
│   ├── database/
│   └── api/
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── integration/
│   └── golden/
├── docs/
│   ├── architecture.md
│   ├── algorithm.md
│   ├── licenses.md
│   └── privacy.md
└── AGENTS.md
```

## Suggested MVP stack

### Backend/core

Python 3.12+

Reasons:
- excellent geospatial/data ecosystem;
- fast iteration;
- easy EXIF/subprocess integration;
- good clustering libraries;
- good local AI ecosystem.

Likely packages:
- `pydantic`
- `sqlalchemy` or `sqlmodel`
- `scikit-learn`
- `numpy`
- `Pillow`
- `imagehash`
- `haversine` or custom geographic utilities
- `pytest`

### Metadata

Use **ExifTool** as the canonical metadata extraction engine when practical.

Do not implement a new EXIF parser unless necessary.

Wrapper responsibilities:
- run ExifTool in batch mode;
- parse JSON;
- normalize tag names;
- normalize dates/time zones;
- map metadata to internal Asset schema.

Repository:
https://github.com/exiftool/exiftool

### Database

SQLite.

Store:
- asset index;
- hashes;
- normalized metadata;
- GPS;
- inferred GPS/location;
- reverse-geocode cache;
- clusters;
- user corrections;
- known places;
- analysis versions;
- commit manifests.

### Desktop GUI

Preferred options, in order to evaluate:

1. **PySide6 / Qt**
   - mature Windows desktop UI;
   - strong filesystem integration;
   - easy packaging.

2. Tauri + React
   - attractive modern UI;
   - more complexity.

For MVP, choose PySide6 unless implementation proves awkward.

### Map

Use an embeddable web map component:
- Leaflet
- OpenStreetMap tiles or configurable tile provider

The UI should support:
- clustered photo markers;
- event polygons/areas;
- route-ish chronological lines when useful;
- zoom to event;
- clicking marker → photo thumbnail;
- clicking event → filter timeline.

Do not copy Google Maps assets/styles directly.

---

# 4. Core data model

## Asset

```python
Asset:
    id
    source_path
    filename
    extension
    media_type

    file_size
    hash_sha256
    perceptual_hash

    width
    height
    duration_seconds

    capture_time_original
    capture_time_normalized
    timezone_source
    timezone_confidence

    gps_original_lat
    gps_original_lon
    gps_original_alt
    gps_accuracy

    gps_inferred_lat
    gps_inferred_lon
    gps_inference_confidence
    gps_inference_method

    country
    region
    city
    locality
    poi

    camera_make
    camera_model
    lens
    software

    source_device_hint

    metadata_quality_score

    event_id
    event_assignment_confidence

    duplicate_group_id
    live_photo_group_id

    excluded
```

## Event

```python
Event:
    id
    start_time
    end_time

    centroid_lat
    centroid_lon

    country
    region
    primary_city
    localities[]

    event_type
    # home_period
    # outing
    # trip
    # travel_leg
    # festival
    # wedding
    # unknown

    proposed_name
    confirmed_name

    confidence

    evidence[]

    manually_modified
```

## KnownPlace

```python
KnownPlace:
    id
    name
    center_lat
    center_lon
    radius_km
    category

# examples:
# Home
# Parents
# Cottage
# Work
```

---

# 5. Metadata extraction and normalization

Extract at minimum:

```text
FileName
FileType
MIMEType
FileSize

DateTimeOriginal
CreateDate
MediaCreateDate
TrackCreateDate
ModifyDate
OffsetTime
OffsetTimeOriginal
TimeZone

GPSLatitude
GPSLongitude
GPSAltitude
GPSPosition

Make
Model
LensModel
Software

ImageWidth
ImageHeight
Duration

ContentIdentifier / Live Photo-related tags where available
```

## Timestamp precedence

Develop and test a timestamp precedence strategy rather than trusting a single tag.

Candidate order for still photos:

1. DateTimeOriginal
2. CreateDate
3. metadata-specific original capture date
4. filename date pattern
5. filesystem creation time
6. filesystem modified time

Videos require their own precedence strategy.

Store:
- selected timestamp;
- all original timestamp candidates;
- why one was selected;
- confidence.

Critical corner case:
- camera clocks may be wrong;
- timezone may be absent;
- exports may modify filesystem timestamps;
- WhatsApp/social exports may strip metadata.

Never discard original values.

---

# 6. Geocoding

## GPS source types

```text
ORIGINAL_EXIF
INFERRED_TEMPORAL
INFERRED_EVENT
MANUAL
AI_ESTIMATE
UNKNOWN
```

These must remain distinguishable forever.

## Reverse geocoding

Investigate Nominatim / OpenStreetMap.

Repository:
https://github.com/osm-search/Nominatim

Cache every result locally.

Never reverse-geocode every photo separately if nearby photos can share a result.

Suggested cache key:
- rounded latitude/longitude or geohash.

Example:

```text
45.50192,-73.56740
→ Montréal
→ Québec
→ Canada
```

## Naming hierarchy

The desired human label depends on context.

Examples:

Local outing:
```text
Laurentides
```

International city trip:
```text
Madrid
```

Multi-city trip:
```text
Austria 2026
```

The naming engine must be separate from the clustering engine.

---

# 7. Missing GPS inference

This is a major product feature.

## Level 1 — interpolation between GPS neighbors

Example:

```text
14:02 GPS Madrid
14:03 JPEG no GPS
14:04 JPEG no GPS
14:06 GPS Madrid
```

Infer Madrid for the middle assets.

Potential criteria:
- both surrounding anchors are geographically close;
- time gap is below configurable threshold;
- no contradictory anchor exists;
- preferably same source device/camera sequence.

## Level 2 — nearest temporal anchor

Example:

```text
10:00–15:00 known Madrid photos
12:20 camera JPEG no GPS
```

Assign to Madrid with lower confidence.

## Level 3 — event membership

Once a stable event has been identified, GPS-less media inside the event time range can inherit the event location with a lower confidence level.

Useful for digicam imports.

## Level 4 — visual/location inference

V2 only.

Potential evidence:
- OCR signs;
- landmarks;
- architecture;
- visual similarity to GPS-tagged photos shot nearby in time;
- local image embeddings.

Never overwrite GPS metadata with inferred locations automatically.

---

# 8. Trip/event clustering algorithm

This is the heart of the product.

Avoid a simplistic “one DBSCAN over all GPS points” design.

Use a layered approach.

## Stage A — chronological sessions

Sort assets by normalized capture time.

Break into rough sessions on very large time gaps.

Possible starting thresholds to tune:
- > 12 h can suggest a new session;
- > 24 h strongly suggests a new session;
- but multi-day trips must remain joinable later.

Thresholds are heuristics, not hard truths.

## Stage B — spatial anchors

Use GPS-tagged assets to create anchor observations.

Aggregate near-identical bursts so 300 photos taken at one concert do not overweight one location.

## Stage C — stay detection

Detect periods where the user remains inside a geographic radius.

Possible starting values:
- local micro-location: 0.25–1 km
- city stay: 5–20 km
- region: 25–75 km

Hierarchy matters.

## Stage D — home baseline detection

Allow explicit Home configuration.

Eventually infer recurrent home zone, but do not silently save a precise home address.

Home behavior is different from travel behavior.

Example:

```text
Montréal for 40 days
→ not necessarily one "event"
```

The app may group home periods by:
- month;
- major detected outings;
- manual preference.

## Stage E — travel transition detection

Strong boundary signals:
- country change;
- large geographic jump;
- airport-like movement;
- overnight displacement;
- long temporal gap plus new distant location.

Example:

```text
Montréal
Madrid
Kraków
Kramarzówka
Warsaw
Montréal
```

Should produce logical travel segments.

## Stage F — regional merge

Nearby towns should sometimes become one region.

Example:

```text
Sainte-Agathe-des-Monts
Val-David
Saint-Sauveur
```

Possible result:

```text
Laurentides
```

Use:
- administrative region;
- distance;
- contiguous dates;
- user preference.

## Stage G — temporal merge/split

Two geographically similar clusters separated by a short gap may be one event.

Two visually/logically distinct events at the same location can be separate.

Example:

```text
Montréal — normal life
ÎleSoniq — Parc Jean-Drapeau
Montréal — normal life
```

This is where venue/event enrichment can improve the result later.

---

# 9. Confidence model

Every event assignment and inferred location gets a confidence score.

Example model:

```text
1.00 exact EXIF GPS
0.98 manually confirmed
0.95 GPS interpolation between close anchors
0.90 same burst/session + close GPS anchor
0.80 event-based temporal inference
0.65 visual/semantic inference
<0.60 requires review
```

Do not hard-code these exact values permanently; calibrate using fixtures.

UI states:

```text
High confidence
Medium confidence
Needs review
Unknown
```

---

# 10. Event-name enrichment — V2

Goal:
Detect named real-world events such as:

```text
ÎleSoniq 2026
Osheaga
Canadian Grand Prix
friend's wedding
Christmas
ski weekend
```

## Evidence fusion

Never use one signal alone.

Example candidate:

```text
Location:
Parc Jean-Drapeau, Montréal

Dates:
2026-08-08 → 2026-08-09

Asset density:
487 photos/videos

Visual evidence:
stage
crowd
concert lighting
festival wristband

Public calendar candidate:
ÎleSoniq

Candidate confidence:
0.91
```

UI:

```text
We think this may be:
ÎleSoniq 2026

[Accept] [Rename] [Ignore]
```

## Possible event resolver

Input:
- geographic bounding box;
- date range;
- city;
- optional POI;
- visual labels.

Candidate sources:
- public event APIs;
- venue calendars;
- web search as an opt-in enrichment;
- local user calendar in a future integration.

Privacy rule:
Only send date/place/query data unless user explicitly enables image upload.

## AI/vision pipeline

Prefer local models where practical.

Possible tasks:
- CLIP/SigLIP-style embeddings;
- scene classification;
- OCR;
- object detection;
- face grouping;
- semantic nearest-neighbor search.

Example tags:

```text
concert
stage
crowd
night
festival
ski
wedding
beach
museum
restaurant
```

These are evidence, not final truth.

---

# 11. GUI specification

## Main screen

Three primary views:

```text
Timeline | Map | Events
```

### Timeline

Apple/Google Photos-like chronological browsing.

Features:
- year/month/day navigation;
- virtualized thumbnail grid;
- event headers;
- confidence badges;
- filter by source/camera/location.

### Map

Map should be a first-class feature.

Display:
- photo marker clusters;
- event cluster boundaries;
- chronological movement;
- selected event;
- thumbnails on click;
- number of assets;
- date range.

Interactions:
- box/lasso select map points;
- merge selected locations;
- rename region;
- assign place;
- split event geographically.

### Events

Cards:

```text
┌──────────────────────────────┐
│ Madrid                       │
│ Sep 8 – Sep 11, 2026         │
│ 623 assets                   │
│ Spain                        │
│ Confidence: High             │
│ [Review] [Rename] [...]      │
└──────────────────────────────┘
```

Event card hero image:
- automatically choose a representative image;
- user can change it.

## Review workspace

Two-pane layout:

```text
LEFT
Event list

CENTER
Photo grid / timeline

RIGHT
Event properties / map / evidence
```

Actions:
- drag & drop asset between events;
- merge;
- split at selected timestamp;
- split selected images;
- assign location;
- rename;
- change event type;
- exclude.

---

# 12. Folder output strategy

Default destination pattern:

```text
YYYY-MM-DD to YYYY-MM-DD - Event Name
```

Configurable patterns:

```text
YYYY - Event Name
YYYY-MM - City
YYYY-MM-DD - Event Name
Country / YYYY-MM - City
```

Example:

```text
Photos\
├── 2026-07-18 to 2026-07-21 - Laurentides\
├── 2026-09-08 to 2026-09-11 - Madrid\
├── 2026-09-11 to 2026-09-14 - Krakow\
└── 2026-09-25 to 2026-09-28 - Warsaw\
```

Filename collisions:
never overwrite.

Possible safe collision strategy:

```text
IMG_0001.JPG
IMG_0001__2.JPG
```

Prefer preserving filenames unless user chooses rename mode.

---

# 13. Duplicate handling

At minimum detect:

## Exact duplicates
SHA-256.

## Likely visual duplicates
Perceptual hash.

## Edited versions
Future:
image embedding similarity + dimensions/timestamps.

Never delete duplicates automatically.

UI:

```text
Duplicate group
- original HEIC
- exported JPEG
- WhatsApp compressed JPEG
```

Allow:
- keep all;
- prefer original quality;
- exclude derivative from organized output.

---

# 14. Live Photos / paired assets

Important for iPhone exports.

Treat photo + motion/video pair as a logical unit where pairing metadata supports it.

Moving/copying an asset should keep its Live Photo companion together.

---

# 15. Performance requirements

Target:
- 10,000 assets: comfortable
- 50,000 assets: practical
- 100,000+ assets: should remain usable

Rules:
- batch ExifTool extraction;
- lazy thumbnail generation;
- thumbnail cache;
- incremental re-scan;
- never recompute unchanged hashes/metadata unnecessarily;
- use database indexes;
- background worker threads/processes;
- UI must remain responsive.

Scan state should be resumable.

---

# 16. Privacy and security

Local-first by default.

Settings page must clearly show:

```text
Metadata stays local: YES
Photo content sent externally: NO
Reverse geocoding: OpenStreetMap/Nominatim [enabled]
Event web enrichment: [disabled by default]
Cloud vision: [disabled by default]
```

If cloud enrichment is enabled, show exactly what data may leave the machine.

Never upload images invisibly.

---

# 17. Open-source projects to study

Important:
**Do not blindly copy source code.**
Inspect licenses before integrating any code or dependency.

We want to borrow:
- ideas;
- architecture patterns;
- UX concepts;
- algorithms described in docs;
- permissively licensed components when legally compatible.

We should maintain:

```text
docs/licenses.md
```

with every external dependency/repository and its license.

## Immich

https://github.com/immich-app/immich

Study for:
- excellent photo-library UX;
- timeline;
- map;
- external library patterns;
- metadata extraction workflows;
- duplicate handling;
- machine-learning architecture;
- thumbnails;
- people/search concepts.

Current repository license:
AGPL-3.0.

**Commercial strategy:** study heavily, but do not copy AGPL implementation code into a proprietary PhotoTrips codebase without deliberately accepting the licensing consequences.

## PhotoPrism

https://github.com/photoprism/photoprism

Study for:
- maps/places;
- geocoding;
- photo indexing;
- metadata;
- labels;
- local photo-management architecture.

Current core licensing is copyleft / AGPL-related. Verify exact current terms before reuse.

Again: use as architectural/product research unless license strategy explicitly permits source reuse.

## PictoPy

https://github.com/AOSSIE-Org/PictoPy

Interesting because its roadmap/issues discuss:
- smart albums;
- GPS locality/city/region grouping;
- timestamp fallback;
- event albums.

GPL-3.0. Treat primarily as research unless license strategy accepts GPL implications.

## ExifTool

https://github.com/exiftool/exiftool

Use as the metadata engine, subject to verifying packaging/distribution license requirements before commercial distribution.

Prefer invoking it as a separate executable/process over copying its implementation.

## Nominatim

https://github.com/osm-search/Nominatim

Study/use for reverse geocoding.

For production:
- respect public-service usage policy;
- cache;
- rate-limit;
- consider self-hosting or a commercial provider if needed.

## PhotoPrism Vision

https://github.com/photoprism/photoprism-vision

Interesting for AI experimentation.

Repository indicates Apache-2.0 licensing at time of review, making it especially worth evaluating as a reusable source/reference.

## PhotoManager

https://github.com/Hawkynt/PhotoManager

Study:
- EXIF/GPS/date organization;
- manual map picker;
- GPX sync;
- reverse geocoding;
- face/object features;
- duplicate workflow.

Verify license before using code.

## facet

Search:
https://github.com/ncoevoet/facet

Study:
- timeline viewer;
- Leaflet photo map;
- marker clustering.

Verify license before reuse.

## photostat

https://github.com/ppound/photostat

Study:
- interactive GPS map;
- timeline visualization;
- metadata analytics.

Verify license.

## Wanderstamp

https://github.com/sinful1992/wanderstamp

Very relevant conceptually:
- travel-oriented photo visualization;
- photos without GPS;
- Immich integration.

Study UX and workflow.
Verify license.

## travel-photo-map

https://github.com/guralbrian/travel-photo-map

Study as visual inspiration for turning a trip into an interactive map.

## PictoPy smart-album issue

Search repository issue around:
“AI Powered Smart Albums (Automatic People, Events...)”

This is especially relevant to our proposed temporal + GPS fallback design.

---

# 18. Licensing strategy

This must be addressed before significant source reuse.

Goal:
Preserve the option for PhotoTrips to become commercial/proprietary or dual-licensed.

Therefore:

## Allowed by default

- original code written for PhotoTrips;
- permissive dependencies (MIT/BSD/Apache-2.0), after verification;
- independent implementation of general ideas/algorithms;
- external command-line tools when distribution terms are understood.

## Requires explicit review

- GPL code;
- AGPL code;
- GPL/AGPL libraries linked/imported directly;
- copied source snippets;
- code generated by adapting copyleft implementation details too closely.

## Rule for Codex

When researching a repository:

1. record repository URL;
2. inspect LICENSE;
3. summarize what idea/component is useful;
4. classify:
   - STUDY_ONLY
   - SAFE_DEPENDENCY
   - NEEDS_LICENSE_REVIEW
5. do not copy copyleft source into PhotoTrips unless explicitly instructed.

Create:

```text
docs/third-party-research.md
docs/licenses.md
```

This is a product-engineering safeguard, not legal advice.

---

# 19. Suggested implementation phases

## Phase 0 — repository research

Codex should:
- clone or inspect relevant public projects in a `research/` workspace OUTSIDE the production source tree;
- inspect architecture;
- inspect licenses;
- write comparative notes.

Deliverable:

```text
docs/competitive-architecture-review.md
```

For each project:

```text
Project
License
Relevant features
Architecture worth studying
Algorithms worth studying
UX ideas
Code-reuse classification
Things we should do differently
```

Do not begin by merging other repositories.

## Phase 1 — metadata inventory CLI

Build:

```bash
phototrips scan "D:\Photos"
```

Output:
- SQLite database;
- asset count;
- metadata quality statistics;
- GPS coverage;
- date range;
- cameras;
- unsupported files;
- duplicate counts.

No GUI yet.

## Phase 2 — map prototype

Build a minimal local interface:
- scan library;
- map GPS photos;
- timeline;
- click photo marker;
- thumbnail.

This validates the core experience quickly.

## Phase 3 — deterministic clustering

Implement:
- timestamp normalization;
- GPS anchor generation;
- stay detection;
- trip boundaries;
- country-change logic;
- regional merging;
- known home zones.

Produce proposed Events.

## Phase 4 — missing GPS

Implement:
- temporal interpolation;
- neighbor inference;
- event inference;
- confidence/evidence.

Test aggressively with digicam-style fixtures.

## Phase 5 — review GUI

Implement:
- event cards;
- merge;
- split;
- rename;
- map correction;
- drag/drop;
- confidence indicators.

## Phase 6 — safe filesystem organizer

Implement:
- dry run;
- copy mode;
- move mode;
- collision handling;
- log;
- undo manifest.

## Phase 7 — visual intelligence

Implement local:
- embeddings;
- OCR;
- semantic labels;
- representative photo selection;
- screenshot detection.

## Phase 8 — named-event resolver

Implement candidate lookup based on:
- date;
- location;
- venue;
- visual evidence.

Example:
- Parc Jean-Drapeau
- August weekend
- concert/festival imagery
→ suggest ÎleSoniq

Must remain user-confirmed.

---

# 20. Test strategy

Build synthetic fixtures that model real messy libraries.

## Fixture A — clean iPhone trip

```text
Montréal 10 days
Madrid 3 days
Kraków 3 days
Montréal
```

Expected:
trip boundaries correct.

## Fixture B — digicam mixed with iPhone

```text
GPS iPhone
GPS-less Canon JPEG sequence
GPS iPhone
```

Expected:
camera JPEGs inherit event location with appropriate confidence.

## Fixture C — Laurentides regional outing

Locations:
- Sainte-Agathe
- Val-David
- Saint-Sauveur

Expected:
one Laurentides event under regional preference.

## Fixture D — festival inside home city

```text
Montréal normal life
2-day dense Parc Jean-Drapeau media burst
Montréal normal life
```

MVP:
may identify a distinct outing/event based on density/time/location.

V2:
may propose named festival when external/vision evidence supports it.

## Fixture E — wrong camera clock

Camera is exactly +6 hours or +1 day relative to iPhone.

Expected:
do not silently force alignment.
Flag suspicious clock offset.

Future feature:
offer bulk camera clock correction for analysis only.

## Fixture F — no metadata

Expected:
Unknown / Needs review.
Never fabricate certainty.

## Fixture G — screenshots

Expected:
screenshots do not distort geographic event detection.

## Fixture H — duplicate exports

HEIC original + JPEG export + WhatsApp copy.

Expected:
duplicate/derivative grouping.

---

# 21. Potential intelligent heuristics

These should be experimentally measured.

## Photo density anomaly

If a user normally takes 5–20 photos/day in Montréal but suddenly takes 500 assets in six hours inside a 1 km radius, that period is probably a meaningful event.

This helps detect:
- concerts;
- weddings;
- festivals;
- museums;
- sporting events.

## Movement entropy

Low spatial entropy + high photo density:
likely event/venue.

High spatial movement over several days:
likely travel.

## Recurrence

Locations visited frequently:
- Home;
- Work;
- Parents;
- cottage/family property.

Do not create an “event” for every recurrent home visit unless configured.

## Camera co-occurrence

A GPS-less digicam sequence overlapping a GPS-tagged phone sequence is strong evidence that both belong to the same event.

---

# 22. Product differentiation

Do NOT position as another Google Photos clone.

Primary wedge:

> **Automatically reconstruct trips and events from a messy local photo archive.**

Differentiators:
- local-first;
- physical folder organization;
- explainable event detection;
- missing-GPS reconstruction;
- interactive map;
- review-first workflow;
- good Windows experience;
- handles mixed iPhone + digital-camera libraries;
- potentially detects named events.

Possible marketing lines:

> Turn 10 years of messy photos into trips automatically.

> Your photos know where you've been. PhotoTrips turns that into folders.

> Drop your camera roll. Get your life organized into events.

---

# 23. Possible future features

- multi-user / couples library;
- recognize which phone/camera belongs to which person;
- face recognition;
- “best photos” ranking;
- automatic trip recap;
- trip route animation;
- create printable travel book;
- calendar integration;
- import Google Maps Timeline data;
- GPX integration;
- Apple Photos export/import helpers;
- Immich integration;
- NAS watcher;
- automatic new-import processing;
- event suggestions;
- cloud sync optional;
- mobile companion;
- smart search.

---

# 24. Immich integration strategy

Immich may already solve much of the visualization/library problem.

Therefore PhotoTrips should not unnecessarily recreate every photo-management feature.

Evaluate two modes:

## Standalone

PhotoTrips maintains its own:
- thumbnail DB;
- map;
- timeline;
- event organization.

## Immich companion

PhotoTrips:
- analyzes filesystem/external library;
- creates/updates event metadata;
- optionally creates albums in Immich through supported APIs;
- deep-links into Immich for browsing.

This could significantly reduce scope while preserving our unique event-reconstruction engine.

Do not couple the core clustering algorithm to Immich.

---

# 25. Codex working instructions

Codex: treat this document as the product source of truth.

Before writing substantial implementation code:

1. Create an implementation plan.
2. Research the listed repositories.
3. Inspect current licenses.
4. Create `docs/competitive-architecture-review.md`.
5. Create `docs/licenses.md`.
6. Propose the final MVP architecture.
7. Keep production code independent from copyleft reference repositories unless explicitly approved.
8. Build Phase 1 first.
9. Add tests before destructive filesystem behavior.
10. Never operate destructively on the user's real photo library during development.

Use a test fixture directory such as:

```text
./sample_library/
```

until the application has safe dry-run and logging.

For every major milestone:
- run tests;
- summarize changes;
- list unresolved risks;
- update documentation.

---

# 26. First Codex task

Use this prompt after adding this file to a new repository:

```text
Read PROJECT_SPEC.md completely.

Your first task is NOT to build the whole product.

1. Research the open-source repositories listed in section 17.
2. Inspect their current licenses and relevant architecture.
3. Do not copy copyleft source code.
4. Write:
   - docs/competitive-architecture-review.md
   - docs/licenses.md
   - docs/proposed-mvp-architecture.md
5. Identify which existing components we should reuse, which projects should only inspire us, and what PhotoTrips must implement independently.
6. Then scaffold the repository and implement Phase 1 only:
   a local read-only media scanner that extracts metadata in batch,
   normalizes it into SQLite, computes hashes, and prints summary statistics.
7. Add automated tests and a synthetic sample-library generator.
8. Do not move, rename, delete, or edit any photo.
9. Stop after Phase 1 is working and tested, and summarize what should happen in Phase 2.
```

---

# 27. Definition of MVP success

Given a real folder containing several thousand mixed iPhone and digicam photos, PhotoTrips can:

1. scan without touching originals;
2. show a chronological library;
3. show GPS-tagged assets on a map;
4. detect major trips and location changes;
5. group nearby cities into sensible regional outings;
6. place many GPS-less digicam photos into the correct event through temporal context;
7. display uncertainty;
8. let the user correct the proposal;
9. safely copy the final organization into folders.

Named real-world event detection such as “ÎleSoniq” is a **V2 enrichment**, not required for MVP.

---

# 28. Core design principle

The product should not ask:

> “What folder does this JPEG belong in?”

It should ask:

> **“What was the user doing at this point in their life?”**

A folder is only the final representation of that reconstructed event.
