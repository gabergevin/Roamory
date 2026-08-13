# Privacy architecture

PhotoTrips is local-first. Scanning, hashing, metadata extraction, clustering, thumbnails, and missing-GPS inference run locally. Source media is opened read-only during analysis.

## Reverse geocoding

Disabled until the user enables a provider. For the Europe 2025 development evaluation, the user explicitly approved Nominatim.

Privacy-minimizing behavior:

- cluster original GPS locally first;
- transmit only rounded stay centroids (three decimal places, roughly neighbourhood scale);
- never transmit photos, filenames, hashes, device identifiers, exact asset timestamps, or individual photo coordinates;
- cache every response in SQLite;
- display the configured provider and network state;
- keep provider selection replaceable.

The evaluation transmitted nine rounded centroids once. A repeat used nine cached results and made zero requests.

## Public Nominatim constraints

The adapter identifies PhotoTrips with a custom User-Agent, is single-threaded, waits at least 1.1 seconds between requests, and caches responses. The public service is suitable only for low-volume development/evaluation. A commercial product must use a reviewed commercial provider or self-hosted deployment, retain attribution, and allow provider changes without a software update.

Reverse geocoding returns the closest suitable OpenStreetMap object, not guaranteed ground truth. Results remain proposals and are reviewable.
