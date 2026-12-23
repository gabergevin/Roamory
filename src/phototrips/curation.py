"""Explainable, local-first representative-photo selection."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime


def _score(asset: Mapping) -> float:
    """Rank technical usefulness without claiming to judge the memory itself."""
    filename = str(asset.get("filename") or "").lower()
    software = str(asset.get("software") or "").lower()
    width = int(asset.get("width") or 0)
    height = int(asset.get("height") or 0)
    megapixels = min((width * height) / 1_000_000, 12) / 12
    score = float(asset.get("metadata_quality_score") or 0) * 2
    score += megapixels
    score += float(asset.get("sharpness") or 0) * 1.25
    score += float(asset.get("exposure") or 0)
    score += 0.25 if asset.get("gps_latitude") is not None else 0
    if "screenshot" in filename or "screen shot" in filename or "screenshot" in software:
        score -= 3
    return score


def _chronology(asset: Mapping) -> tuple[str, int]:
    return (asset.get("capture_time_normalized") or "", int(asset["id"]))


def _same_burst(left: Mapping, right: Mapping) -> bool:
    """Compare only timestamps that share a defensible time basis."""
    if not left.get("perceptual_hash") or not right.get("perceptual_hash"):
        return False
    try:
        a = datetime.fromisoformat(left.get("capture_time_normalized") or "")
        b = datetime.fromisoformat(right.get("capture_time_normalized") or "")
        # A local wall-clock timestamp without an offset is not safely
        # comparable to an absolute instant. Keep both instead of guessing.
        if (a.utcoffset() is None) != (b.utcoffset() is None):
            return False
        if abs((a - b).total_seconds()) > 120:
            return False
        return (int(left["perceptual_hash"], 16) ^ int(right["perceptual_hash"], 16)).bit_count() <= 5
    except (TypeError, ValueError):
        return False


def curate_representatives(assets: Sequence[Mapping], limit: int = 12) -> list[int]:
    """Choose a bounded, time-balanced shortlist without overruling favorites.

    Exact byte copies collapse to one representative. Within visually similar
    bursts, preserve explicit favorites over nonfavorites; keep distinct
    favorited files as separate candidates. The final gallery size still
    limits selection, even when there are more favorites than slots.
    """
    if limit < 1:
        return []
    exact: list[Mapping] = []
    hash_indexes: dict[str, int] = {}
    for asset in sorted(assets, key=_chronology):
        if asset.get("media_type") != "image" or asset.get("hidden_from_story"):
            continue
        digest = asset.get("sha256")
        if digest and digest in hash_indexes:
            index = hash_indexes[digest]
            if asset.get("favorite") and not exact[index].get("favorite"):
                exact[index] = asset
            continue
        if digest:
            hash_indexes[digest] = len(exact)
        exact.append(asset)

    unique: list[Mapping] = []
    for asset in sorted(exact, key=_chronology):
        matching = [
            index for index in range(max(0, len(unique) - 12), len(unique))
            if _same_burst(asset, unique[index])
        ]
        if matching and not asset.get("favorite"):
            continue
        if matching:
            # A later favorite displaces redundant nonfavorites, but does not
            # erase a different, explicitly favorited photo.
            for index in reversed(matching):
                if not unique[index].get("favorite"):
                    del unique[index]
        unique.append(asset)
    if len(unique) <= limit:
        return [int(asset["id"]) for asset in unique]

    selected = []
    for bucket in range(limit):
        start = round(bucket * len(unique) / limit)
        end = max(start + 1, round((bucket + 1) * len(unique) / limit))
        candidates = unique[start:end]
        best = max(candidates, key=lambda value: (bool(value.get("favorite")), _score(value), -(int(value["id"]))))
        selected.append(best)
    return [int(asset["id"]) for asset in selected]
