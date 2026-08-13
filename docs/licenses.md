# Third-party licensing register

Verified 2026-08-12 from repository license files and project documentation. This register is an engineering safeguard, not legal advice. A classification permits evaluation only; distribution must be reviewed again against the exact pinned version, transitive dependencies, model weights, map data, and service terms.

| Project/component | License observed | Intended relationship | Classification | Notes |
|---|---|---|---|---|
| [Immich](https://github.com/immich-app/immich) | AGPL-3.0 | Product/architecture research; possible API companion | STUDY_ONLY | Do not copy or adapt implementation code into proprietary PhotoTrips. API integration must remain an optional boundary. |
| [PhotoPrism](https://github.com/photoprism/photoprism) | AGPL-3.0 with commercial licensing available; docs separately licensed | Indexing, metadata, places and UX research | STUDY_ONLY | Trademark and commercial terms also matter. |
| [PictoPy](https://github.com/AOSSIE-Org/PictoPy) | GPL-3.0 | Smart-album and event UX research | STUDY_ONLY | General ideas may be independently implemented. |
| [ExifTool](https://github.com/exiftool/exiftool) | Perl Artistic License or GPL (dual terms stated upstream) | Separate metadata CLI process | NEEDS_LICENSE_REVIEW | Backtest uses workspace-local portable 13.59, archive SHA-256 `44B512B25AF500724BA579D0A53C8FC5851628B692DD5E5D94AE4A15C2CBA9EC`. Do not copy modules. Confirm distribution obligations before bundling. |
| [Nominatim](https://github.com/osm-search/Nominatim) | GPL-2.0-or-later; returned OSM data is ODbL | Optional reverse-geocoding service in later phase | NEEDS_LICENSE_REVIEW | No Phase 1 dependency. Public instance has a separate usage policy: identification, caching, rate limits, attribution, and no bulk geocoding. Self-hosting is operationally heavy. |
| [PhotoPrism Vision](https://github.com/photoprism/photoprism-vision) | Apache-2.0 observed in repository | Later local vision service evaluation | SAFE_DEPENDENCY candidate | Recheck service, model, and weight licenses independently before adoption. |
| [PhotoManager](https://github.com/Hawkynt/PhotoManager) | License not established with sufficient confidence during this review | Windows UX, EXIF/GPS, GPX, duplicates research | NEEDS_LICENSE_REVIEW | No code or package reuse until the repository license and each downloaded model are verified. |
| [facet](https://github.com/ncoevoet/facet) | MIT | Timeline/map/local-analysis research | SAFE_DEPENDENCY candidate | Architecture is substantially heavier than Phase 1; individual ML models retain their own licenses. No code copied. |
| [photostat](https://github.com/ppound/photostat) | MIT | Metadata analytics, map and duplicate UX research | SAFE_DEPENDENCY candidate | Its OpenSearch/Java architecture is not suitable for the lightweight local MVP. No code copied. |
| [Wanderstamp](https://github.com/sinful1992/wanderstamp) | No reliable license evidence established | Trip-oriented/Immich workflow research | NEEDS_LICENSE_REVIEW | Treat as all-rights-reserved unless a valid license is found. |
| [travel-photo-map](https://github.com/guralbrian/travel-photo-map) | No reliable license evidence established | Map storytelling inspiration | NEEDS_LICENSE_REVIEW | Visual ideas only; do not reuse assets or code. |
| [Leaflet](https://github.com/Leaflet/Leaflet) | BSD-2-Clause | Phase 2 embedded map candidate | SAFE_DEPENDENCY candidate | Preserve copyright/license notices. |
| [GeoNames](https://www.geonames.org/) cities15000 data | CC BY 4.0 | Bundled offline world city naming | SAFE_DATA_DEPENDENCY | Commercial use permitted with attribution. Bundled extract is modified only by parsing at runtime; source SHA-256 `AF24E095C9C5A19D50AE72EB5618FA9EEAD77B14306CD59CD1488AE253577772`. Display attribution in product notices before release. |
| [Globe.GL](https://github.com/vasturiano/globe.gl) | MIT | Interactive globe research | STUDY_ONLY | Evaluated but not shipped. Phase 11 uses an original dependency-free Canvas globe to avoid WebGL/transitive packaging overhead. |
| [Natural Earth](https://www.naturalearthdata.com/) 1:110m countries | Public domain (GeoJSON conversion CC0-1.0) | Realistic offline globe coastlines and country boundaries | SAFE_DATA_DEPENDENCY | Natural Earth states all raster and vector releases are public domain. Bundled GeoJSON SHA-256 `A2FABA6D84AEB04246240EE301C5E94A1A32B0E294A2C97094262FD0A6AE3C16`. |
| Python | PSF License | Core runtime | SAFE_DEPENDENCY candidate | Packaging review still required. |
| SQLite | Public domain | Embedded database | SAFE_DEPENDENCY candidate | Confirm the binary bundled by the selected Python distribution. |
| [pywebview](https://github.com/r0x0r/pywebview) | BSD-3-Clause | Native Windows WebView shell | SAFE_DEPENDENCY candidate | Uses WebView2 on Windows. Pin and audit exact release/transitives before shipping. |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller) | GPL-2.0-or-later with bootloader exception | Windows executable builder only | SAFE_BUILD_TOOL candidate | The exception permits proprietary bundles; do not distribute a modified bootloader without a new review. |
| Microsoft Edge WebView2 Runtime | Microsoft runtime distribution terms | Evergreen rendering runtime | NEEDS_LICENSE_REVIEW | Prefer Evergreen; verify runtime detection, redistribution terms, and installer behavior before release. |
| [Inno Setup](https://jrsoftware.org/) | Upstream custom terms; commercial license program | Installer builder candidate | NEEDS_LICENSE_REVIEW | Configuration is included for evaluation. Purchase/review the applicable commercial license before a commercial production build. |

## Policy

- Production code is original unless a reviewed dependency is explicitly recorded here.
- `research/` is gitignored and must remain outside the production package. No research repository is vendored.
- Copyleft source is study-only by default. Avoid source-level imitation; write requirements and tests, then implement independently.
- “SAFE_DEPENDENCY candidate” is not approval to ship. Pin versions, collect notices, scan transitives, and review model/data licenses before release.
- Keep ExifTool across a process boundary. Phase 1 detects it on `PATH`; the basic fallback does not claim full metadata coverage.
