"""Offline contract experiment; no server or production integration.

Translate the documented Immich DTO subset into metadata-only references.
No network, tokens, source files, images, shared database, or writes to Immich.
"""
from dataclasses import asdict, dataclass
from typing import Mapping, Sequence
from uuid import UUID
import math

@dataclass(frozen=True)
class MediaReference:
    source_scope: str
    asset_id: str
    kind: str
    captured_at: str | None
    local_date_time: str | None
    latitude: float | None
    longitude: float | None
    favorite_source: bool | None
    availability: str

def normalize_coordinate(value, bound):
    if isinstance(value,(float,int)) and not isinstance(value,bool) and math.isfinite(value) and abs(value)<=bound:
        return float(value)
    return None

def map_asset(scope: str, dto: Mapping) -> MediaReference:
    """Scope is an opaque local connection+account ID, never a URL or key."""
    if not scope or not scope.isascii() or len(scope)>80 or not all(c.isalnum() or c in '_-' for c in scope):
        raise ValueError("Use an opaque scope identifier")
    asset_id=str(UUID(str(dto["id"])))
    kind=dto.get("type")
    if kind not in ("IMAGE","VIDEO"):
        raise ValueError("Unsupported asset kind")
    exif=dto.get("exifInfo") or {}
    if not isinstance(exif,Mapping):
        exif={}
    def text_or_none(value):return value if isinstance(value,str) and value else None
    lat,lon=normalize_coordinate(exif.get("latitude"),90),normalize_coordinate(exif.get("longitude"),180)
    # Geographic location is either an actual pair or unknown; no inference.
    if lat is None or lon is None:lat=lon=None
    available="unavailable" if dto.get("isTrashed") is True or dto.get("isOffline") is True else "reported"
    if dto.get("isTrashed") is not False or dto.get("isOffline") is not False:
        if available!="unavailable":available="unknown"
    favorite=dto.get("isFavorite")
    return MediaReference(scope,asset_id,kind,text_or_none(dto.get("fileCreatedAt")),text_or_none(dto.get("localDateTime")),lat,lon,favorite if isinstance(favorite,bool) else None,available)

def merge_snapshot(previous: Sequence[MediaReference], scope: str, pages: Sequence[Mapping], *, complete: bool) -> list[MediaReference]:
    """Upsert by (scope, asset_id). Only a verified complete listing can mark missing.
    Absence never deletes local story references. Cursors and completeness would
    be verified by a separately implemented real transport.
    """
    state={(row.source_scope,row.asset_id):row for row in previous}
    seen=set()
    for page in pages:
        for dto in page["assets"]["items"]:
            item=map_asset(scope,dto);key=(scope,item.asset_id);state[key]=item;seen.add(key)
    if complete:
        for key,item in list(state.items()):
            if key[0]==scope and key not in seen:
                state[key]=MediaReference(**(asdict(item)|{"availability":"not_in_listing"}))
    return list(state.values())

def allowed_read(method: str, relative_path: str, query: Mapping|None=None) -> bool:
    """Proposed local allowlist check; no HTTP implementation in this experiment.
    Only metadata search/info and bounded thumbnails. A redirect is not a new
    authorization; transport must refuse redirects to originals or other hosts.
    """
    if method=="POST" and relative_path=="/api/search/metadata":
        return not query
    if method!="GET":return False
    parts=relative_path.split("/")
    if len(parts) not in (4,5) or parts[:3]!=["","api","assets"]:
        return False
    try:UUID(parts[3])
    except ValueError:return False
    if len(parts)==4:return not query
    return parts[4]=="thumbnail" and dict(query or {})=={"size":"thumbnail"}
