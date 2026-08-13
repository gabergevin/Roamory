# Competitive architecture review

Research date: 2026-08-12. This review used public repository license files, READMEs, documentation, and issues. No third-party repository was cloned into production and no source was copied.

## Executive findings

PhotoTrips should not become a general photo server. Immich and PhotoPrism validate read-only external libraries, indexed metadata, background jobs, thumbnail caches, maps, and timeline virtualization, but their copyleft implementations are study-only. Our defensible core is an independent, explainable event-reconstruction engine with a Windows review-and-commit workflow.

The MVP should reuse ExifTool through a process boundary, SQLite, and later Leaflet. It should implement timestamp provenance, inference, hierarchical clustering, event naming, confidence, corrections, and safe filesystem manifests independently. An optional Immich companion can reduce browsing scope without coupling the core engine.

## Projects

### Immich

- License: AGPL-3.0 — **STUDY_ONLY**.
- Relevant features: external libraries, timeline, map clusters with mini-timeline, thumbnails, job processing, duplicates, Live Photos, metadata-only edits.
- Architecture worth studying: discrete server, web/mobile clients, machine-learning service, durable background jobs, generated-asset cache, database-backed library state.
- UX ideas: map selection synchronized to a timeline; progressive thumbnail loading; duplicate review rather than automatic deletion.
- Do differently: desktop/local single-user defaults, event-first navigation, explainable assignments, and explicit commit manifests. Preserve a headless core that can later feed Immich through supported APIs.

### PhotoPrism

- License: AGPL-3.0 / commercial terms — **STUDY_ONLY**.
- Relevant features: metadata merging, sidecars, RAW/video handling, maps/places, search, indexing, Live Photos, quality signals.
- Architecture worth studying: indexed originals separated from generated thumbnails/sidecars and configurable external tools.
- Algorithms worth studying conceptually: metadata quality, place hierarchy, incremental indexing, derivative/stack relationships.
- Do differently: SQLite-first Windows desktop rather than a server stack; keep location naming separate from clustering; never expose destructive WebDAV-like behavior in early phases.

### PictoPy

- License: GPL-3.0 — **STUDY_ONLY**.
- Relevant features: roadmap discussion around smart albums, GPS locality/city/region grouping, events, and timestamp fallbacks.
- Useful lesson: smart albums are computed views and user corrections must outlive re-analysis.
- Do differently: start with deterministic, fixture-driven event reconstruction and explicit evidence rather than a broad AI-album label.

### ExifTool

- License: dual terms stated as the same terms as Perl (Artistic or GPL) — **NEEDS_LICENSE_REVIEW** for redistribution.
- Relevant features: broad still/video/RAW metadata support and stable JSON batch output.
- Reuse plan: invoke a user-installed executable as a separate process, request numeric JSON values, normalize into our schema, retain raw results, and record tool/version provenance.
- Do differently: PhotoTrips owns precedence, timezone confidence, schema, errors, incremental scan state, and tests. It never uses ExifTool write flags during analysis.

### Nominatim

- License: GPL-2.0-or-later; OSM-derived data has ODbL obligations — **NEEDS_LICENSE_REVIEW**.
- Relevant features: reverse geocoding and structured administrative hierarchy.
- Reuse plan: later provider adapter with local rounded-coordinate/geohash cache, deduplication, attribution, identifiable user agent, conservative rate limiting, and explicit opt-in/network disclosure.
- Do differently: never query once per asset; resolve spatial anchors or cache cells. Keep provider-neutral normalized place records.

### PhotoPrism Vision

- License: Apache-2.0 observed — **SAFE_DEPENDENCY candidate**, subject to model licenses.
- Relevant features: separate vision service, model configuration, labels/captions.
- Architecture lesson: isolate optional heavyweight inference behind a versioned API and background queue.
- Do differently: no vision dependency for event detection; model outputs are evidence with provenance, not factual metadata.

### PhotoManager

- License: not confidently verified — **NEEDS_LICENSE_REVIEW**.
- Relevant features: Windows photo management, EXIF/GPS/date organization, manual map correction, GPX alignment, duplicate and local-model workflows.
- UX ideas: map picker, explicit import strategies, graceful degradation when optional models are absent.
- Do differently: reduce Phase 1 scope, preserve all timestamp candidates, and require dry-run manifests before any file operation.

### facet

- License: MIT — **SAFE_DEPENDENCY candidate**.
- Relevant features: local scanning, SQLite, timeline, Leaflet-style marker clustering, burst/similarity grouping, local ML, responsive gallery.
- Architecture worth studying: local analysis pipeline feeding a separate viewer and optional GPU profiles.
- Do differently: avoid importing its full AI stack; PhotoTrips needs temporal/geospatial event evidence before aesthetic scoring.

### photostat

- License: MIT — **SAFE_DEPENDENCY candidate**.
- Relevant features: read-mostly metadata indexing, ExifTool RAW support, map, exact/perceptual duplicates, charts, sidecars, opt-in local/cloud intelligence.
- Architecture worth studying: portable custom metadata and CLI separation for long tasks.
- Do differently: OpenSearch is too operationally expensive for the desktop MVP; SQLite FTS/R-tree extensions can cover early scale. Do not write sidecars next to originals by default.

### Wanderstamp

- License: not confidently verified — **NEEDS_LICENSE_REVIEW**.
- Relevant features: trip visualization, missing-GPS workflow, Immich integration.
- UX ideas: trip-centric map narrative and companion mode.
- Do differently: offline standalone operation and evidence-backed missing-location inference are mandatory.

### travel-photo-map

- License: not confidently verified — **NEEDS_LICENSE_REVIEW**.
- Relevant features: interactive route/story presentation.
- UX ideas: chronological route line, event-level viewport, representative thumbnails.
- Do differently: treat route lines as approximate visualizations, never inferred ground truth; handle privacy and offline tile/provider behavior.

## Independent PhotoTrips components

- Timestamp candidate preservation, precedence, timezone/clock anomaly detection.
- Spatial-anchor aggregation and layered stay/trip/event clustering.
- Missing-GPS inference with confidence and evidence trails.
- Known places and privacy-preserving home behavior.
- Naming engine, user corrections, analysis-version migration.
- Review model and safe dry-run/copy/move/undo manifests.
- Windows packaging, background work, crash recovery, and incremental scanning.

## Research boundary

If deeper source research is needed later, clone into a sibling or otherwise separate `research/` workspace, record the revision and license, and produce behavior/architecture notes only. Never paste copyleft implementation into issues, prompts, tests, or production code.
