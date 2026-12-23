"""Cached, explainable visual measurements computed from small derivatives."""

from __future__ import annotations

import io
import sqlite3
import time
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat, UnidentifiedImageError

from .thumbnails import ThumbnailCache


QUALITY_VERSION = "thumbnail-signals-v1"


def _grayscale_pixels(image: Image.Image) -> list[int]:
    """Pillow 10/11 use getdata; newer Pillow exposes the same L pixel order."""
    flattened = getattr(image, "get_flattened_data", None)
    return list(flattened() if flattened is not None else image.getdata())


def measure_image(data: bytes) -> dict:
    with Image.open(io.BytesIO(data)) as image:
        gray = image.convert("L")
        pixels = _grayscale_pixels(gray)
        mean = ImageStat.Stat(gray).mean[0]
        edges = gray.filter(ImageFilter.FIND_EDGES)
        edge_variance = ImageStat.Stat(edges).var[0]
        clipped_dark = sum(value <= 5 for value in pixels) / len(pixels)
        clipped_bright = sum(value >= 250 for value in pixels) / len(pixels)
        sample = gray.resize((9, 8))
        values = _grayscale_pixels(sample)
        bits = [values[row * 9 + column] > values[row * 9 + column + 1] for row in range(8) for column in range(8)]
        perceptual_hash = f"{sum(int(bit) << index for index, bit in enumerate(bits)):016x}"
        exposure = max(0.0, 1.0 - abs(mean - 127.5) / 127.5 - clipped_dark - clipped_bright)
        sharpness = min(1.0, edge_variance / 1800)
        return {"sharpness": round(sharpness, 4), "exposure": round(exposure, 4), "mean_luminance": round(mean, 2), "clipped_dark": round(clipped_dark, 4), "clipped_bright": round(clipped_bright, 4), "entropy": round(gray.entropy(), 4), "perceptual_hash": perceptual_hash}


def analyze_library(database: Path, thumbnails: ThumbnailCache, progress=None, limit: int | None = None) -> dict:
    started = time.monotonic();db=sqlite3.connect(database)
    try:
        scan=db.execute("SELECT id FROM scans WHERE completed=1 ORDER BY id DESC LIMIT 1").fetchone()
        if not scan:return {"processed":0,"reused":0,"failed":0,"elapsed_seconds":0}
        rows=db.execute("SELECT id,source_path,sha256 FROM assets WHERE scan_id=? AND media_type='image' ORDER BY id",(scan[0],)).fetchall()
        if limit is not None:rows=rows[:limit]
        processed=reused=failed=0
        for index,(asset_id,source_path,digest) in enumerate(rows,1):
            cached=db.execute("SELECT 1 FROM asset_quality WHERE sha256=? AND algorithm_version=? UNION ALL SELECT 1 FROM asset_quality_failures WHERE sha256=? AND algorithm_version=?",(digest,QUALITY_VERSION,digest,QUALITY_VERSION)).fetchone()
            if cached:reused+=1
            else:
                try:
                    data,mime=thumbnails.get_or_create(Path(source_path),digest)
                    if mime!="image/jpeg":raise UnidentifiedImageError
                    values=measure_image(data)
                    db.execute("INSERT OR REPLACE INTO asset_quality(sha256,algorithm_version,sharpness,exposure,mean_luminance,clipped_dark,clipped_bright,entropy,perceptual_hash) VALUES(?,?,?,?,?,?,?,?,?)",(digest,QUALITY_VERSION,values["sharpness"],values["exposure"],values["mean_luminance"],values["clipped_dark"],values["clipped_bright"],values["entropy"],values["perceptual_hash"]));processed+=1
                except (OSError,UnidentifiedImageError) as error:
                    failed+=1;db.execute("INSERT OR REPLACE INTO asset_quality_failures(sha256,algorithm_version,reason) VALUES(?,?,?)",(digest,QUALITY_VERSION,type(error).__name__))
            if index%50==0:db.commit()
            if progress:progress(stage="quality",current=index,total=len(rows),message="Improving trip highlights")
        db.commit();elapsed=round(time.monotonic()-started,2)
        return {"processed":processed,"reused":reused,"failed":failed,"total":len(rows),"elapsed_seconds":elapsed,"images_per_second":round(len(rows)/elapsed,2) if elapsed else 0,"algorithm_version":QUALITY_VERSION}
    finally:db.close()
