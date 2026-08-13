# PhotoTrips market and product research — August 2026

This review focuses on why people enjoy leading photo libraries and travel
journals, what PhotoTrips should adopt, and what must remain independently
implemented. It is product research, not permission to copy source or design.

## The central finding

Photo managers win on **retrieval**: fast timelines, search, people, places,
duplicates, and automatic resurfacing. Travel journals win on **meaning**: an
ordered route, named stops, a cover, a few selected photos, human notes, stats,
and a replay or book. PhotoTrips' differentiated opportunity is to reconstruct
the latter automatically from the former while remaining local-first.

Users do not want 1,450 equally weighted thumbnails. They want an editable answer
to: “Where did we go, how long were we there, what happened, and which pictures
best tell it?”

## Product landscape

| Product | Why users value it | Gap PhotoTrips can own |
|---|---|---|
| Apple Photos | Trips collections automatically group travel by location and open with a best-photo summary. Deep platform integration makes the result feel effortless. | Windows/local-folder reconstruction, explainability, physical organization, mixed-camera handling. |
| Google Photos | Excellent search, automatic albums and Memories, location heatmap, visible-area photo grid, and a daily path tied to the scrolling timeline. | Local ownership, deterministic boundaries, safe folder output, reviewable inference. |
| Immich | Modern Google-Photos-like timeline, map, Memories, albums, sharing, favorites, stacks, faces, and smart search in a self-hosted product. | Trip reconstruction is not its core; PhotoTrips can later create Immich albums through an API boundary. AGPL source stays study-only. |
| PhotoPrism | Strong Places, Moments, Calendar, Regions, automatic location/time moments, review queue, album promotion, and selectable covers. | More deliberate travel narrative and missing-GPS reconstruction. AGPL source stays study-only. |
| Mylio Photos | Local-first control, huge-library performance, LifeCalendar, events, maps, people, albums without moving files, calendar context, and device sync. | Automatic trip segmentation plus explainable proposed physical folders. |
| Polarsteps | A trip becomes ordered “steps” with route, photos, notes and stats; automatic tracking works offline; the result becomes a shareable journal/book. | Reconstruct past trips from an existing archive automatically and privately. |
| FindPenguins | Footprints, automatic tracker, private sharing, route flyover video, and editable travel books. | No manual trip logging required; local archive-first workflow. |
| Journi | Low-effort chronological story, route maps, text/timestamps, and polished printed output. | More accurate automatic reconstruction and transparent evidence. |
| Google Earth Projects | Photorealistic spatial context plus placemarks, routes, photos, videos, chapters, controlled viewpoints, and presentation/fly-to narrative. | Personal offline memory reconstruction. Google imagery is not reusable as an offline basemap without commercial terms. |
| Relive-style products | A moving route with photos appearing at the right moments creates an emotionally effective short replay. | Generate replays from years of past media, locally and without fitness tracking. |

## Why their UX feels better

1. **Progressive disclosure.** Start with a cover and title; expose maps, stops,
   photos, metadata and editing only as the user enters the memory.
2. **A narrative unit.** “Step” or “chapter” is more human than “cluster.”
3. **Curation.** A handful of good images gives an album identity; the whole
   camera roll remains available but does not dominate.
4. **Spatial + temporal coupling.** Moving the timeline updates the route; choosing
   a stop filters photos; selecting a photo reveals its day and place.
5. **Low-risk correction.** Rename, move a stop, set a cover, add a note, merge or
   split without destroying originals.
6. **Reward.** Stats, visited countries, animated routes, rediscovered memories,
   books and shareable replays make cleanup feel worthwhile.
7. **Context from people and calendars.** “Trip with family” and “wedding” are more
   meaningful than coordinates alone.

## Adopt now

- Travel taxonomy based on meaning:
  - **Highlights:** away from Québec, including international and out-of-province travel.
  - **Laurentides:** recurring family getaways.
  - **Local:** smaller Québec outings.
  - **Needs review:** sparse or ambiguous proposals.
- Duration-aware destination phases. Two countries with seven or more observed
  days each become separate headline trips; brief transit attaches to the nearest
  phase and remains visible as a stop.
- Country → city drill-down on the globe, chronological route, and a clickable
  list of named stops.
- A memory page organized as cover → summary → route/stops → selected photos →
  evidence/editing.

## Highest-value next backlog

### Story editor

- Persistent title, subtitle, cover and short trip note.
- Day/chapter cards with city, duration, route segment, best photos and optional text.
- Reorder or hide stops without changing metadata.
- “What happened here?” prompts rather than a blank essay box.

### Automatic curation

- Pick diverse representative photos across days and cities.
- Suppress screenshots, duplicates, blurred frames and burst redundancy.
- Preserve user favorites and manual cover selection across re-analysis.
- Local scene/quality models only after model and weight licenses are audited.

### Spatial experience

- Country and city clustering with labels that appear at meaningful zoom levels.
- Route animation synchronized with photos.
- Optional online terrain/satellite provider only with explicit privacy disclosure,
  API key, caching rules and commercial terms. Keep a complete offline vector mode.
- KML/GPX export for viewing a reviewed trip in Google Earth or another map app.

### Time and boundary intelligence

- Display observed residence time separately from calendar span.
- Treat airports, border crossings and single-hour country observations as transit.
- Surface competing split suggestions with an explanation and one-click compare.
- Learn from accepted splits per user without silently changing old albums.

### Completion and sharing

- Safe copy-mode organizer after album review.
- Local HTML/PDF trip story export and optional travel-book layout.
- Animated memory replay export.
- Optional Immich companion that creates albums through supported APIs.

## Open-source and licensing posture

- Immich and PhotoPrism remain **STUDY_ONLY** because of AGPL licensing.
- Mylio, Polarsteps, FindPenguins, Journi, Google Photos and Google Earth are
  commercial-product research only; no code or protected visual assets are used.
- Globe.GL remains a permissive MIT candidate, but the current renderer is original.
- Natural Earth public-domain boundaries and GeoNames CC BY 4.0 place data remain
  compatible data dependencies with notices recorded in `docs/licenses.md`.
- TREK and other new travel-journal repositories require exact license review
  before any dependency or source reuse. Product ideas alone are independently
  implemented from requirements and tests.

## Sources reviewed

- Apple Photos travel collections documentation.
- Google Photos location/map and Timeline documentation.
- Immich official feature and API documentation.
- PhotoPrism Places, Moments and sharing documentation.
- Mylio LifeCalendar, Events, Map and local-first product documentation.
- Polarsteps tracker and step documentation.
- FindPenguins support documentation.
- Journi travel-book product documentation.
- Google Earth Projects and storytelling documentation.
- Current community discussions around past-trip import, route correction,
  photo-with-words storytelling, GPX import and map replay.
