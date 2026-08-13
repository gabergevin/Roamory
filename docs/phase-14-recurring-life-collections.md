# Phase 14 milestone: recurring life collections

## Outcome

Roamory no longer proposes one flat folder list where everyday Montreal photos,
Laurentides visits, and destination travel compete equally. The virtual,
read-only organization preview now has three stable roots:

- `Trips` for destination travel and other away journeys.
- `Montreal` for home-area media, subdivided by capture date and a more precise
  offline locality when the available metadata or gazetteer supports one.
- `Laurentides` for recurring visits, subdivided by the dates of each visit and
  retaining detected locality children.

Montreal media is recovered directly from the latest indexed GPS library. It is
not converted into fake trips merely to make it visible in organization.

## Real-library validation

Against analysis run 5, the dry-run projection produced 32 travel entries, 176
Montreal date entries containing 1,068 GPS-linked assets, and 60 Laurentides
visit entries. The preview reported zero filesystem changes.

## Safety

This remains a projection only. No folder was created and no photo was copied,
moved, renamed, edited, or deleted.
