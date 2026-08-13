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


def curate_representatives(assets: Sequence[Mapping], limit: int = 12) -> list[int]:
    """Choose a time-balanced shortlist while suppressing exact duplicates.

    The result is deterministic so a re-open does not unexpectedly change covers.
    """
    if limit < 1:
        return []
    unique = []
    seen_hashes = set()
    for asset in sorted(assets, key=lambda value: (value.get("capture_time_normalized") or "", value["id"])):
        if asset.get("media_type") != "image" or asset.get("hidden_from_story"):
            continue
        digest = asset.get("sha256")
        if digest and digest in seen_hashes:
            continue
        if digest:
            seen_hashes.add(digest)
        visual_hash = asset.get("perceptual_hash")
        captured = asset.get("capture_time_normalized")
        if visual_hash and captured:
            moment = datetime.fromisoformat(captured)
            redundant = False
            for previous in reversed(unique[-12:]):
                previous_hash = previous.get("perceptual_hash")
                previous_time = previous.get("capture_time_normalized")
                if not previous_hash or not previous_time or abs((moment-datetime.fromisoformat(previous_time)).total_seconds()) > 120:
                    continue
                if (int(visual_hash,16)^int(previous_hash,16)).bit_count() <= 5:
                    redundant = True;break
            if redundant:
                continue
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
