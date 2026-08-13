import json, sqlite3
from dataclasses import asdict
from pathlib import Path
from .models import AssetRecord

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, source_root TEXT NOT NULL, started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, extraction_engine TEXT NOT NULL, completed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS assets (id INTEGER PRIMARY KEY, scan_id INTEGER NOT NULL REFERENCES scans(id), source_path TEXT NOT NULL, filename TEXT NOT NULL, extension TEXT NOT NULL, media_type TEXT NOT NULL, file_size INTEGER NOT NULL, modified_time TEXT NOT NULL, sha256 TEXT NOT NULL, extraction_engine TEXT NOT NULL, mime_type TEXT, width INTEGER, height INTEGER, duration_seconds REAL, capture_time_original TEXT, capture_time_normalized TEXT, timestamp_source TEXT, timestamp_confidence REAL NOT NULL, gps_latitude REAL, gps_longitude REAL, gps_altitude REAL, camera_make TEXT, camera_model TEXT, lens TEXT, software TEXT, content_identifier TEXT, metadata_quality_score REAL NOT NULL, raw_metadata_json TEXT NOT NULL, UNIQUE(scan_id, source_path));
CREATE INDEX IF NOT EXISTS idx_assets_sha256 ON assets(sha256);
CREATE INDEX IF NOT EXISTS idx_assets_capture_time ON assets(capture_time_normalized);
CREATE INDEX IF NOT EXISTS idx_assets_gps ON assets(gps_latitude, gps_longitude);
CREATE TABLE IF NOT EXISTS unsupported_files (scan_id INTEGER NOT NULL REFERENCES scans(id), source_path TEXT NOT NULL, extension TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS asset_cache (source_path TEXT PRIMARY KEY, file_size INTEGER NOT NULL, modified_time TEXT NOT NULL, extraction_engine TEXT NOT NULL, record_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS analysis_runs (id INTEGER PRIMARY KEY, scan_id INTEGER NOT NULL REFERENCES scans(id), algorithm_version TEXT NOT NULL, config_name TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, analysis_run_id INTEGER NOT NULL REFERENCES analysis_runs(id), parent_event_id INTEGER REFERENCES events(id), event_type TEXT NOT NULL, proposed_name TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL, confidence REAL NOT NULL, country TEXT, region TEXT, city TEXT, evidence_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS event_assets (event_id INTEGER NOT NULL REFERENCES events(id), asset_id INTEGER NOT NULL REFERENCES assets(id), assignment_confidence REAL NOT NULL, evidence_json TEXT NOT NULL, PRIMARY KEY(event_id, asset_id));
CREATE INDEX IF NOT EXISTS idx_events_analysis ON events(analysis_run_id, parent_event_id);
CREATE TABLE IF NOT EXISTS asset_groups (id INTEGER PRIMARY KEY, scan_id INTEGER NOT NULL REFERENCES scans(id), group_type TEXT NOT NULL, group_key TEXT NOT NULL, UNIQUE(scan_id,group_type,group_key));
CREATE TABLE IF NOT EXISTS asset_group_members (group_id INTEGER NOT NULL REFERENCES asset_groups(id), asset_id INTEGER NOT NULL REFERENCES assets(id), role TEXT NOT NULL, PRIMARY KEY(group_id,asset_id));
CREATE TABLE IF NOT EXISTS event_corrections (event_id INTEGER PRIMARY KEY REFERENCES events(id), confirmed_name TEXT, excluded INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS review_operations (id INTEGER PRIMARY KEY, analysis_run_id INTEGER NOT NULL REFERENCES analysis_runs(id), operation_type TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, undone_at TEXT);
CREATE INDEX IF NOT EXISTS idx_review_operations_run ON review_operations(analysis_run_id,id);
CREATE TABLE IF NOT EXISTS clock_diagnostics (analysis_run_id INTEGER NOT NULL REFERENCES analysis_runs(id), device_key TEXT NOT NULL, sample_count INTEGER NOT NULL, median_offset_minutes REAL, status TEXT NOT NULL, evidence_json TEXT NOT NULL, PRIMARY KEY(analysis_run_id,device_key));
CREATE TABLE IF NOT EXISTS story_preferences (event_id INTEGER PRIMARY KEY REFERENCES events(id), title TEXT, subtitle TEXT, note TEXT, cover_asset_id INTEGER REFERENCES assets(id), updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS asset_preferences (asset_id INTEGER PRIMARY KEY REFERENCES assets(id), favorite INTEGER NOT NULL DEFAULT 0, hidden_from_story INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS asset_quality (sha256 TEXT NOT NULL, algorithm_version TEXT NOT NULL, sharpness REAL NOT NULL, exposure REAL NOT NULL, mean_luminance REAL NOT NULL, clipped_dark REAL NOT NULL, clipped_bright REAL NOT NULL, entropy REAL NOT NULL, perceptual_hash TEXT NOT NULL, analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(sha256,algorithm_version));
CREATE TABLE IF NOT EXISTS asset_quality_failures (sha256 TEXT NOT NULL, algorithm_version TEXT NOT NULL, reason TEXT NOT NULL, analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(sha256,algorithm_version));
CREATE TABLE IF NOT EXISTS favorite_file_cache (source_path TEXT PRIMARY KEY, file_size INTEGER NOT NULL, modified_time INTEGER NOT NULL, sha256 TEXT NOT NULL);
"""

class InventoryDatabase:
    def __init__(self, path: Path): self.connection = sqlite3.connect(path); self.connection.executescript(SCHEMA)
    def close(self): self.connection.close()
    def begin_scan(self, root: Path, engine: str) -> int:
        cursor = self.connection.execute("INSERT INTO scans(source_root, extraction_engine) VALUES (?, ?)", (str(root.resolve()), engine)); self.connection.commit(); return int(cursor.lastrowid)
    def add_assets(self, scan_id: int, records: list[AssetRecord]):
        columns = "scan_id source_path filename extension media_type file_size modified_time sha256 extraction_engine mime_type width height duration_seconds capture_time_original capture_time_normalized timestamp_source timestamp_confidence gps_latitude gps_longitude gps_altitude camera_make camera_model lens software content_identifier metadata_quality_score raw_metadata_json".split()
        rows = [(scan_id, str(r.source_path), r.source_path.name, r.extension, r.media_type, r.file_size, r.modified_time, r.sha256, r.extraction_engine, r.mime_type, r.width, r.height, r.duration_seconds, r.capture_time_original, r.capture_time_normalized, r.timestamp_source, r.timestamp_confidence, r.gps_latitude, r.gps_longitude, r.gps_altitude, r.camera_make, r.camera_model, r.lens, r.software, r.content_identifier, r.metadata_quality_score, json.dumps(r.raw_metadata, ensure_ascii=False, default=str)) for r in records]
        self.connection.executemany(f"INSERT INTO assets ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", rows)
        self.connection.execute("INSERT OR IGNORE INTO asset_preferences(asset_id,favorite,hidden_from_story) SELECT fresh.id,old_pref.favorite,old_pref.hidden_from_story FROM assets fresh JOIN assets old ON old.sha256=fresh.sha256 JOIN asset_preferences old_pref ON old_pref.asset_id=old.id WHERE fresh.scan_id=?",(scan_id,))
    def add_unsupported(self, scan_id: int, paths: list[Path]): self.connection.executemany("INSERT INTO unsupported_files VALUES (?, ?, ?)", [(scan_id, str(p.resolve()), p.suffix.lower()) for p in paths])
    def reusable(self, path: Path, file_size: int, modified_time: str, engine: str) -> AssetRecord | None:
        row = self.connection.execute("SELECT record_json FROM asset_cache WHERE source_path=? AND file_size=? AND modified_time=? AND extraction_engine=?", (str(path.resolve()), file_size, modified_time, engine)).fetchone()
        if not row: return None
        data = json.loads(row[0]); data["source_path"] = Path(data["source_path"]); return AssetRecord(**data)
    def update_cache(self, records: list[AssetRecord]):
        rows = []
        for record in records:
            data = asdict(record); data["source_path"] = str(record.source_path)
            rows.append((str(record.source_path), record.file_size, record.modified_time, record.extraction_engine, json.dumps(data, ensure_ascii=False, default=str)))
        self.connection.executemany("INSERT INTO asset_cache VALUES (?, ?, ?, ?, ?) ON CONFLICT(source_path) DO UPDATE SET file_size=excluded.file_size, modified_time=excluded.modified_time, extraction_engine=excluded.extraction_engine, record_json=excluded.record_json", rows)
    def checkpoint(self): self.connection.commit()
    def build_asset_groups(self, scan_id: int):
        rows=self.connection.execute("SELECT id,filename,media_type,sha256,content_identifier,capture_time_normalized FROM assets WHERE scan_id=? ORDER BY id",(scan_id,)).fetchall()
        groups=[]
        by_hash={}
        for row in rows: by_hash.setdefault(row[3],[]).append(row)
        groups += [("exact_duplicate",key,members) for key,members in by_hash.items() if len(members)>1]
        by_pair={}
        for row in rows:
            stem=Path(row[1]).stem.lower().removesuffix("_1"); key=row[4] or stem; by_pair.setdefault(key,[]).append(row)
        groups += [("live_photo",key,members) for key,members in by_pair.items() if any(r[2]=="image" for r in members) and any(r[2]=="video" for r in members)]
        for group_type,key,members in groups:
            cursor=self.connection.execute("INSERT OR IGNORE INTO asset_groups(scan_id,group_type,group_key) VALUES(?,?,?)",(scan_id,group_type,key)); group_id=cursor.lastrowid or self.connection.execute("SELECT id FROM asset_groups WHERE scan_id=? AND group_type=? AND group_key=?",(scan_id,group_type,key)).fetchone()[0]
            self.connection.executemany("INSERT OR IGNORE INTO asset_group_members VALUES(?,?,?)",[(group_id,r[0],"still" if r[2]=="image" else "motion") for r in members])
        return {"exact_duplicate_groups":sum(t=="exact_duplicate" for t,_,_ in groups),"live_photo_groups":sum(t=="live_photo" for t,_,_ in groups)}
    def complete(self, scan_id: int): self.connection.execute("UPDATE scans SET completed=1 WHERE id=?", (scan_id,)); self.connection.commit()
    def summary(self, scan_id: int) -> dict:
        one = lambda sql: self.connection.execute(sql, (scan_id,)).fetchone()[0]
        cameras = [r[0] for r in self.connection.execute("SELECT DISTINCT trim(coalesce(camera_make,'') || ' ' || coalesce(camera_model,'')) FROM assets WHERE scan_id=? AND (camera_make IS NOT NULL OR camera_model IS NOT NULL) ORDER BY 1", (scan_id,))]
        return {"asset_count": one("SELECT count(*) FROM assets WHERE scan_id=?"), "image_count": one("SELECT count(*) FROM assets WHERE scan_id=? AND media_type='image'"), "video_count": one("SELECT count(*) FROM assets WHERE scan_id=? AND media_type='video'"), "gps_count": one("SELECT count(*) FROM assets WHERE scan_id=? AND gps_latitude IS NOT NULL AND gps_longitude IS NOT NULL"), "duplicate_asset_count": one("SELECT coalesce(sum(n-1),0) FROM (SELECT count(*) n FROM assets WHERE scan_id=? GROUP BY sha256 HAVING n>1)"), "unsupported_count": one("SELECT count(*) FROM unsupported_files WHERE scan_id=?"), "date_min": one("SELECT min(capture_time_normalized) FROM assets WHERE scan_id=?"), "date_max": one("SELECT max(capture_time_normalized) FROM assets WHERE scan_id=?"), "average_metadata_quality": round(one("SELECT coalesce(avg(metadata_quality_score),0) FROM assets WHERE scan_id=?"), 3), "cameras": cameras}
    def latest_located_assets(self, date_from=None, date_to=None):
        scan = self.connection.execute("SELECT id FROM scans WHERE completed=1 ORDER BY id DESC LIMIT 1").fetchone()
        if not scan: return None, []
        clauses=["scan_id=?","capture_time_normalized IS NOT NULL","gps_latitude IS NOT NULL","gps_longitude IS NOT NULL"];params=[scan[0]]
        if date_from: clauses.append("capture_time_normalized>=?");params.append(date_from)
        if date_to: clauses.append("capture_time_normalized<?");params.append(date_to)
        rows = self.connection.execute("SELECT id, capture_time_normalized, gps_latitude, gps_longitude, raw_metadata_json FROM assets WHERE "+" AND ".join(clauses)+" ORDER BY capture_time_normalized, id", params).fetchall()
        return scan[0], rows
    def save_analysis(self, scan_id: int, proposals, algorithm_version="phase3-v1", config_name="montreal-default") -> int:
        cursor = self.connection.execute("INSERT INTO analysis_runs(scan_id, algorithm_version, config_name) VALUES (?, ?, ?)", (scan_id, algorithm_version, config_name)); run_id = int(cursor.lastrowid)
        def insert(event, parent_id=None):
            event_cursor = self.connection.execute("INSERT INTO events(analysis_run_id,parent_event_id,event_type,proposed_name,start_time,end_time,confidence,country,region,city,evidence_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (run_id, parent_id, event.event_type, event.proposed_name, event.start.isoformat(), event.end.isoformat(), event.confidence, event.country, event.region, event.city, json.dumps(event.evidence, ensure_ascii=False)))
            event_id = int(event_cursor.lastrowid)
            self.connection.executemany("INSERT INTO event_assets VALUES (?, ?, ?, ?)", [(event_id, asset_id, event.confidence, json.dumps(event.evidence, ensure_ascii=False)) for asset_id in event.asset_ids])
            for child in event.children: insert(child, event_id)
            return event_id
        for proposal in proposals:
            event_id=insert(proposal)
            previous=self.connection.execute("SELECT p.title,p.subtitle,p.note,p.cover_asset_id FROM story_preferences p JOIN events old ON old.id=p.event_id WHERE old.analysis_run_id<>? AND old.parent_event_id IS NULL AND old.proposed_name=? AND date(old.start_time)=date(?) AND date(old.end_time)=date(?) ORDER BY p.updated_at DESC LIMIT 1",(run_id,proposal.proposed_name,proposal.start.isoformat(),proposal.end.isoformat())).fetchone()
            if previous:
                cover_sha=self.connection.execute("SELECT sha256 FROM assets WHERE id=?",(previous[3],)).fetchone() if previous[3] else None
                cover=self.connection.execute("SELECT ea.asset_id FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.sha256=? LIMIT 1",(event_id,cover_sha[0])).fetchone() if cover_sha else None
                self.connection.execute("INSERT INTO story_preferences(event_id,title,subtitle,note,cover_asset_id) VALUES(?,?,?,?,?)",(event_id,previous[0],previous[1],previous[2],cover[0] if cover else None))
        self.connection.commit(); return run_id
