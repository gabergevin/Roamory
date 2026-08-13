# Phase 16 milestone: exact Favorites import

Roamory can import an exported iPhone Favorites folder and match its contents to
the indexed library using SHA-256 fingerprints. Renamed copies still match;
filename coincidences do not. Matches mark the existing memory as favorite, so
the exported album never creates duplicate trip photos. Fingerprints are cached
by path, size, and modification time for resumable incremental imports.

## Real-library result

- Favorite files supplied: 3,157 (17.93 GB).
- Exact file matches: 3,013.
- Unique indexed memories marked favorite: 3,011.
- Unmatched files: 144, expected to be reconsidered after the next library index.
- Ambiguous duplicate matches: 0.
- Database integrity after import: `ok`.

A verified database backup was created before the import. No source file was
modified, moved, renamed, or deleted.
