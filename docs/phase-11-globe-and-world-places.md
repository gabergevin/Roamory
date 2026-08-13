# Phase 11 milestone: interactive globe and world place names

## Outcome

- Replaced the flat coordinate preview with an original Canvas-rendered sphere.
- Replaced prototype hand-drawn land polygons with detailed Natural Earth
  country geometry, country boundaries, atmospheric lighting, and ocean shading.
- Drag rotates the globe; the spin control animates it; the wheel zooms it.
- Selecting a journey rotates and zooms the globe to its centroid.
- A sampled chronological GPS route is drawn locally for the selected journey.
- Added a privacy-preserving route API capped at 400 points.
- Bundled GeoNames cities15000, country, and region data for offline naming.
- Preserved configured Home and Parents semantics ahead of generic city lookup.
- Added a population-aware metropolitan label preference for dense urban areas.

## Real library validation

The 8,715 located assets still produce 91 versioned journey proposals. Previously,
many journeys fell back to labels such as `Location 25.37, 51.55`. The expanded
offline gazetteer recognizes that coordinate as Doha, Qatar and reconstructs its
longer journey across Qatar, China, Laos, and Thailand. One coordinate group was
in the Gulf of St. Lawrence rather than near a city; it receives an honest
geographic-area label rather than a fabricated municipality.

## Licensing

GeoNames data is CC BY 4.0 and permits commercial use with attribution. Globe.GL
was evaluated as an MIT option but is not included. See `docs/licenses.md`.

## Safety

All geocoding and globe rendering run locally. No coordinates, routes, thumbnails,
or photo content leave the computer. Source media remains read-only.
