# Offline route replay (prototype) — 2026-12-23

This change builds on Roamory's existing Canvas/Natural Earth globe and local `/api/trip-route` endpoint. It doesn't add a map provider, API, package, network request or external content. All examples use an intentionally synthetic photo library.

## What changed
- All mapped journeys are selectable by name; the user no longer has to rotate the globe to find a marker.
- Playback now draws only the traversed prefix of chronological recorded GPS samples. Before this change the active globe painter drew the full route despite replayCount changing.
- Pause/resume, scrub by sample count, current captured timestamp, and full-route reset. The map is centered on the selected recorded point while replaying.
- The slider counts samples, **not** time or distance; the polyline joins observed photo locations, **not** a travel/driving itinerary. Missing GPS is not inferred here. One point is viewable but not playable.
- A new trip/reset/reload invalidates previous pending route response; leaving the map stops animation. Avoid repeated spin frames and drawing hidden zero-size canvases.

## Directions for a later visual review
1. **Globe + memory explorer** (implemented): use the existing Canvas globe, local selector and right-hand route controls. Existing story opens on demand. Lowest risk; familiar, no extra data.
2. **Trip story first** (candidate): chronology hero with 3–5 curated photos and offline map thumbnail, jump to each chapter. Reuse existing story preferences/curation; no AI needed. Smallest test: open one synthetic trip from a list.
3. **Atlas collection** (candidate): compact two-dimensional map/chronological destinations plus filters for year/country/favorites. Use existing bundled Natural Earth polygons and location metadata; do not duplicate the globe renderer until a test proves the flat map is easier. Smallest test: 2 fictional trips and three filters.

The design uses a route-strip principle (sample count only, labeled) from the local Diagram Design timeline reference; it is a design reference, not a runtime dependency. Globe.GL and other providers are **not** installed or invoked. Natural Earth geometry is already bundled (public domain, existing license documentation). Existing GeoNames bundled offline gazetteer remains unchanged.

## Verification / run
Run with existing Python/Pillow and Edge:
```powershell
node tests/globe-smoke.mjs "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" <new-local-output-dir>
```
The script generates its own synthetic JPEG illustrations and separate temporary SQLite inventory with eight France-route samples and one Amsterdam point. It binds local service to loopback and uses the actual browser entry point. 9 checks pass: route API; selector; start/pause; scrub and count; full route; leave view; single point; reset; no JS errors or external page requests. Screenshots are synthetic and saved to specified local folder, not Git.

Python `unittest discover -s tests`: 45 of 48 pass. Repeated from unchanged 53fd66f baseline with bytecode writes disabled, exact same failures: two image quality tests use Pillow API get_flattened_data unavailable in installed Pillow 11.1, one read-only SQLite Windows backup test cannot open DB. No unrelated correction, packaging or actual photo-library scan undertaken. Node syntax check passes.

This does not validate real libraries, long geographic paths, actual route segmentation, phone layouts or performance gain at full scale. The renderer maps observed points, not continuous movement; coarse route geometry and globe visibility remain inherent. Use a separate backup/test inventory before real use.
