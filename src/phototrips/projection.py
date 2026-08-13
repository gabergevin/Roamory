from __future__ import annotations

import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from .clustering import default_montreal_config, haversine_km
from .places import GEOGRAPHIC_AREAS, load_cached_places, load_world_places, resolve_local
from .reviews import materialized_events


def safe_name(value):
    return re.sub(r'[<>:"/\\|?*]+', '-', value).strip(' .') or 'Untitled'


def _tree(name, children=(), **extra):
    return {"name": safe_name(name), "children": list(children), **extra}


def _montreal_collection(db, database: Path, scan_id: int):
    home = default_montreal_config().home
    rows = db.execute(
        "SELECT id,capture_time_normalized,gps_latitude,gps_longitude,raw_metadata_json "
        "FROM assets WHERE scan_id=? AND capture_time_normalized IS NOT NULL "
        "AND gps_latitude IS NOT NULL AND gps_longitude IS NOT NULL ORDER BY capture_time_normalized,id",
        (scan_id,),
    )
    by_day = defaultdict(list)
    for asset_id, captured, latitude, longitude, raw_json in rows:
        if haversine_km(latitude, longitude, home.latitude, home.longitude) <= home.radius_km:
            by_day[captured[:10]].append((asset_id, latitude, longitude, json.loads(raw_json or "{}")))
    gazetteer = load_cached_places(database) + GEOGRAPHIC_AREAS + load_world_places()
    days = []
    for day, assets in by_day.items():
        latitude = sum(asset[1] for asset in assets) / len(assets)
        longitude = sum(asset[2] for asset in assets) / len(assets)
        raw_names = [asset[3].get("City") or asset[3].get("Location") for asset in assets]
        place = next((name for name in raw_names if name), None)
        if not place:
            resolved = resolve_local(latitude, longitude, gazetteer)
            place = resolved.city if resolved else "Montreal"
        label = day if place in {"Montreal", "Montréal"} else f"{day} - {place}"
        days.append(_tree(label, asset_count=len(assets), collection="montreal"))
    return _tree("Montreal", days, collection="montreal", asset_count=sum(day["asset_count"] for day in days))


def folder_projection(database: Path, run_id: int | None = None):
    db = sqlite3.connect(database); db.row_factory = sqlite3.Row
    try:
        run = db.execute("SELECT id,scan_id FROM analysis_runs WHERE id=?", (run_id,)).fetchone() if run_id else db.execute("SELECT id,scan_id FROM analysis_runs ORDER BY id DESC LIMIT 1").fetchone()
        if not run:
            return {"analysis_run_id": None, "folders": []}
        rows = materialized_events(db, run[0])
        children = defaultdict(list)
        for row in rows:
            children[row["parent_event_id"]].append(row)

        trips, laurentides = [], []
        for root in children[None]:
            nested = []
            for child in children[root["id"]]:
                if child["event_type"] == "travel_leg":
                    continue
                leaves = [_tree(leaf["display_name"], event_id=leaf["id"]) for leaf in children[child["id"]] if leaf["event_type"] != "travel_leg"]
                nested.append(_tree(child["display_name"], leaves, event_id=child["id"]))
            dated = _tree(f"{root['start_time'][:10]} to {root['end_time'][:10]} - {root['display_name']}", nested, event_id=root["id"])
            places = [root, *(child for child in children[root["id"]])]
            is_laurentides = root["display_name"] == "Laurentides" or any("laurentides" in (place["region"] or "").lower() for place in places)
            (laurentides if is_laurentides else trips).append(dated)

        folders = [
            _tree("Trips", trips, collection="travel"),
            _montreal_collection(db, database, run["scan_id"]),
            _tree("Laurentides", laurentides, collection="laurentides"),
        ]
        return {"analysis_run_id": run[0], "mode": "virtual_dry_run", "filesystem_changes": 0, "folders": folders}
    finally:
        db.close()
