from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

@dataclass(slots=True)
class AssetRecord:
    source_path: Path
    extension: str
    media_type: str
    file_size: int
    modified_time: str
    sha256: str
    extraction_engine: str
    mime_type: str | None = None
    width: int | None = None
    height: int | None = None
    duration_seconds: float | None = None
    capture_time_original: str | None = None
    capture_time_normalized: str | None = None
    timestamp_source: str | None = None
    timestamp_confidence: float = 0.0
    gps_latitude: float | None = None
    gps_longitude: float | None = None
    gps_altitude: float | None = None
    camera_make: str | None = None
    camera_model: str | None = None
    lens: str | None = None
    software: str | None = None
    content_identifier: str | None = None
    metadata_quality_score: float = 0.0
    raw_metadata: dict[str, Any] = field(default_factory=dict)
