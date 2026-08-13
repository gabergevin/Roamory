# Phase 15 milestone: cached photo quality and burst reduction

## Outcome

Roamory can optionally measure cached 320×240 previews for sharpness, exposure,
clipped shadows/highlights, luminance, entropy, and a 64-bit perceptual hash.
The curation engine uses sharpness and exposure as supporting signals, while an
explicit favorite remains stronger. Near-identical images captured within two
minutes are reduced to one story candidate; every original remains in All Photos.

The Import Photos screen exposes this as **Improve automatic highlights**. It is
separate from indexing and trip detection, runs as a background job, reports
progress, and can be safely resumed. Results and unsupported-format failures are
cached by content fingerprint and algorithm version.

## Real-library benchmark

A temporary copy of the 80.27 GB index was used; the production database and
photos were not changed.

- Sample: 300 images.
- Successfully measured: 266.
- Unsupported by the current decoder: 34.
- First pass: 31.2 seconds, or 9.62 images/second.
- Immediate cached pass: 0.08 seconds for the same sample.
- Estimated 7,000-image first pass: approximately 12 minutes on this computer.

HEIC/RAW decoder coverage remains an explicit follow-up. Unsupported files are
now remembered rather than retried on every run.

## Safety

Only source reads and Roamory-owned thumbnail/database writes occur. No original
is edited, moved, renamed, or deleted, and no network or cloud model is used.
