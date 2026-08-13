from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from .clustering import LocatedAsset, default_montreal_config, detect_stays, proposal_to_dict, propose_trips_from_stays
from .database import InventoryDatabase
from .places import GEOGRAPHIC_AREAS, load_cached_places, load_world_places, resolve_local

def analyze_database(database_path: Path, date_from: str | None = None, date_to: str | None = None) -> dict:
    db = InventoryDatabase(database_path)
    try:
        scan_id, rows = db.latest_located_assets(date_from,date_to)
        if scan_id is None: raise ValueError("No completed scan found")
        assets = []; cached_places=load_cached_places(database_path); gazetteer=cached_places+GEOGRAPHIC_AREAS+load_world_places()
        for asset_id, captured, latitude, longitude, raw_json in rows:
            raw = json.loads(raw_json or "{}")
            # Libraries commonly mix EXIF timestamps with and without UTC
            # offsets. Trips use photographed local wall time, so normalize both
            # forms to the same timezone-naive representation before clustering.
            captured_at = datetime.fromisoformat(captured).replace(tzinfo=None)
            assets.append(LocatedAsset(asset_id, captured_at, latitude, longitude, raw.get("Country") or raw.get("GPSCountry"), raw.get("Region") or raw.get("State"), raw.get("City") or raw.get("Location")))
        config=default_montreal_config(); stays=detect_stays(assets,config)
        for stay in stays:
            if stay.known_place:
                stay.city=stay.known_place.name;stay.region=stay.known_place.region;stay.country=stay.known_place.country
                continue
            local=resolve_local(stay.latitude,stay.longitude,gazetteer)
            if local:
                stay.city,stay.region,stay.country=local.city,local.region,local.country; stay.confidence=max(stay.confidence,.94); stay.evidence.append(f"stay centroid resolved offline from GeoNames: {local.city}, {local.country}")
        proposals = propose_trips_from_stays(stays,config); run_id = db.save_analysis(scan_id, proposals, config_name=f"montreal:{date_from or '*'}:{date_to or '*'}")
        return {"analysis_run_id": run_id, "scan_id": scan_id, "date_from":date_from,"date_to":date_to,"located_asset_count": len(assets), "trip_count": len(proposals), "trips": [proposal_to_dict(event) for event in proposals]}
    finally: db.close()
