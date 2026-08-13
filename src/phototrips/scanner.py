from __future__ import annotations
import hashlib, json, mimetypes, os, re, shutil, subprocess, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from .models import AssetRecord

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".heic", ".heif", ".png", ".gif", ".tif", ".tiff", ".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".rw2", ".orf", ".mov", ".mp4", ".m4v", ".avi", ".mts", ".3gp"}
VIDEO_EXTENSIONS = {".mov", ".mp4", ".m4v", ".avi", ".mts", ".3gp"}
FILENAME_DATE = re.compile(r"(?P<y>19\d{2}|20\d{2})[-_]?(?P<m>0[1-9]|1[0-2])[-_]?(?P<d>0[1-9]|[12]\d|3[01])(?:[-_ ]?(?P<h>[01]\d|2[0-3])(?P<mi>[0-5]\d)(?P<s>[0-5]\d))?")

def discover_media(root: Path) -> tuple[list[Path], list[Path]]:
    media, unsupported = [], []
    for base, dirs, files in os.walk(root):
        dirs.sort(key=str.casefold)
        for name in sorted(files, key=str.casefold):
            path = Path(base, name)
            (media if path.suffix.lower() in SUPPORTED_EXTENSIONS else unsupported).append(path)
    return media, unsupported

def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size): digest.update(chunk)
    return digest.hexdigest()

def _number(value):
    if value is None: return None
    if isinstance(value, (int, float)): return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None

def _parse_timestamp(value: object) -> str | None:
    if not value: return None
    try: return datetime.fromisoformat(str(value).strip().replace(":", "-", 2)).isoformat()
    except ValueError: return None

def _select_timestamp(meta: dict, path: Path) -> tuple[str, str, float]:
    tags = ["MediaCreateDate", "TrackCreateDate", "CreateDate"] if path.suffix.lower() in VIDEO_EXTENSIONS else ["DateTimeOriginal", "CreateDate", "SubSecDateTimeOriginal"]
    for tag in tags:
        parsed = _parse_timestamp(meta.get(tag))
        if parsed: return parsed, tag, 0.9 if tag in {"DateTimeOriginal", "MediaCreateDate"} else 0.8
    match = FILENAME_DATE.search(path.stem)
    if match:
        p = match.groupdict(default="00")
        return datetime(*(int(p[k]) for k in ("y", "m", "d", "h", "mi", "s"))).isoformat(), "filename", 0.55
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat(), "filesystem_modified", 0.2

class MetadataExtractor:
    def __init__(self, executable: str | None = None, batch_size: int = 250):
        self.executable = executable or shutil.which("exiftool")
        self.batch_size = batch_size
    @property
    def engine(self) -> str: return "exiftool" if self.executable else "filesystem-fallback"
    def extract_batch(self, paths: Iterable[Path]) -> dict[str, dict]:
        paths = list(paths)
        if not self.executable or not paths: return {str(p.resolve()): {} for p in paths}
        result = {}
        tags = "FileName FileType MIMEType FileSize# DateTimeOriginal CreateDate MediaCreateDate TrackCreateDate ModifyDate OffsetTime OffsetTimeOriginal TimeZone GPSLatitude# GPSLongitude# GPSAltitude# ImageWidth# ImageHeight# Duration# Make Model LensModel Software ContentIdentifier".split()
        for offset in range(0, len(paths), self.batch_size):
            batch = paths[offset:offset + self.batch_size]
            with tempfile.TemporaryDirectory(prefix="phototrips-exiftool-") as temporary:
                argument_file = Path(temporary, "paths.txt")
                argument_file.write_text("\n".join(str(path) for path in batch), encoding="utf-8", newline="\n")
                command = [self.executable, "-json", "-G", "-n", "-charset", "filename=UTF8", *[f"-{t}" for t in tags], "-@", str(argument_file)]
                done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
            if done.returncode not in (0, 1): raise RuntimeError(f"ExifTool failed ({done.returncode}): {done.stderr.strip()}")
            for row in json.loads(done.stdout or "[]"):
                flat = {key.split(":", 1)[-1]: value for key, value in row.items()}
                source = row.get("SourceFile") or flat.get("SourceFile")
                if source: result[str(Path(source).resolve())] = flat
        return result

def build_record(path: Path, meta: dict, engine: str) -> AssetRecord:
    stat = path.stat(); capture, source, confidence = _select_timestamp(meta, path)
    lat, lon = _number(meta.get("GPSLatitude")), _number(meta.get("GPSLongitude"))
    quality = min(1.0, 0.2 + (0.25 if source != "filesystem_modified" else 0) + (0.3 if lat is not None and lon is not None else 0) + (0.15 if meta.get("Make") or meta.get("Model") else 0) + (0.1 if meta.get("ImageWidth") else 0))
    width, height = _number(meta.get("ImageWidth")), _number(meta.get("ImageHeight"))
    return AssetRecord(source_path=path.resolve(), extension=path.suffix.lower(), media_type="video" if path.suffix.lower() in VIDEO_EXTENSIONS else "image", file_size=stat.st_size, modified_time=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(), sha256=sha256_file(path), extraction_engine=engine, mime_type=meta.get("MIMEType") or mimetypes.guess_type(path.name)[0], width=int(width) if width is not None else None, height=int(height) if height is not None else None, duration_seconds=_number(meta.get("Duration")), capture_time_original=str(meta.get(source)) if source in meta else None, capture_time_normalized=capture, timestamp_source=source, timestamp_confidence=confidence, gps_latitude=lat, gps_longitude=lon, gps_altitude=_number(meta.get("GPSAltitude")), camera_make=meta.get("Make"), camera_model=meta.get("Model"), lens=meta.get("LensModel"), software=meta.get("Software"), content_identifier=meta.get("ContentIdentifier"), metadata_quality_score=quality, raw_metadata=meta)
