from __future__ import annotations
import json, sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from .clustering import haversine_km

@dataclass(slots=True)
class Inference:
    asset_id: int
    latitude: float
    longitude: float
    confidence: float
    method: str
    evidence: list[str]

def _wall_time(value: str) -> datetime:
    return datetime.fromisoformat(value).replace(tzinfo=None)

def infer_missing_locations(database_path: Path, max_interpolation_hours=6.0, max_nearest_hours=12.0, max_anchor_distance_km=50.0) -> dict:
    db = sqlite3.connect(database_path)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS asset_location_inferences (analysis_run_id INTEGER NOT NULL REFERENCES analysis_runs(id), asset_id INTEGER NOT NULL REFERENCES assets(id), latitude REAL NOT NULL, longitude REAL NOT NULL, confidence REAL NOT NULL, method TEXT NOT NULL, evidence_json TEXT NOT NULL, PRIMARY KEY(analysis_run_id, asset_id))")
        run = db.execute("SELECT id, scan_id FROM analysis_runs ORDER BY id DESC LIMIT 1").fetchone()
        if not run: raise ValueError("Run trip analysis before missing-GPS inference")
        run_id, scan_id = run
        rows = db.execute("SELECT id,capture_time_normalized,gps_latitude,gps_longitude FROM assets WHERE scan_id=? AND capture_time_normalized IS NOT NULL ORDER BY capture_time_normalized,id", (scan_id,)).fetchall()
        parsed = [(row[0], _wall_time(row[1]), row[2], row[3]) for row in rows]; anchors = [(i,t,lat,lon) for i,t,lat,lon in parsed if lat is not None and lon is not None]
        companion_rows=db.execute("SELECT m.asset_id,a.gps_latitude,a.gps_longitude,a.id FROM asset_group_members m JOIN asset_group_members sibling ON sibling.group_id=m.group_id AND sibling.asset_id<>m.asset_id JOIN asset_groups g ON g.id=m.group_id AND g.group_type='live_photo' JOIN assets a ON a.id=sibling.asset_id WHERE a.gps_latitude IS NOT NULL AND a.gps_longitude IS NOT NULL").fetchall(); companions={row[0]:row[1:] for row in companion_rows}
        results = []
        for asset_id, captured, lat, lon in parsed:
            if lat is not None and lon is not None: continue
            if asset_id in companions:
                c_lat,c_lon,c_id=companions[asset_id]; results.append(Inference(asset_id,c_lat,c_lon,.99,"INFERRED_LIVE_PHOTO_COMPANION",[f"original GPS inherited from Live Photo companion {c_id}","logical media pair relationship"])); continue
            before = next((a for a in reversed(anchors) if a[1] <= captured), None); after = next((a for a in anchors if a[1] >= captured), None)
            inference = None
            if before and after:
                total = (after[1]-before[1]).total_seconds(); gap_h = total/3600
                distance = haversine_km(before[2],before[3],after[2],after[3])
                if total >= 0 and gap_h <= max_interpolation_hours and distance <= max_anchor_distance_km:
                    ratio = 0 if total == 0 else (captured-before[1]).total_seconds()/total
                    inference = Inference(asset_id, before[2]+(after[2]-before[2])*ratio, before[3]+(after[3]-before[3])*ratio, 0.95, "INFERRED_TEMPORAL", [f"between original GPS anchors {before[0]} and {after[0]}", f"anchor gap {gap_h:.2f} hours", f"anchor distance {distance:.2f} km", "comparison uses local wall-clock time because timezone metadata is mixed"])
            if not inference:
                nearest = min(anchors, default=None, key=lambda a: abs((a[1]-captured).total_seconds()))
                if nearest:
                    delta_h = abs((nearest[1]-captured).total_seconds())/3600
                    if delta_h <= max_nearest_hours: inference = Inference(asset_id, nearest[2], nearest[3], 0.82, "INFERRED_NEAREST_TEMPORAL", [f"nearest original GPS anchor {nearest[0]}", f"temporal distance {delta_h:.2f} hours"])
            if inference: results.append(inference)
        db.executemany("INSERT OR REPLACE INTO asset_location_inferences VALUES (?,?,?,?,?,?,?)", [(run_id,r.asset_id,r.latitude,r.longitude,r.confidence,r.method,json.dumps(r.evidence)) for r in results]); db.commit()
        return {"analysis_run_id": run_id, "missing_gps_count": sum(1 for _,_,lat,lon in parsed if lat is None or lon is None), "inferred_count": len(results), "unresolved_count": sum(1 for _,_,lat,lon in parsed if lat is None or lon is None)-len(results), "method_counts": {method: sum(r.method==method for r in results) for method in sorted(set(r.method for r in results))}}
    finally: db.close()
