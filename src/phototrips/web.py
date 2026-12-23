from __future__ import annotations
import json, mimetypes, sqlite3, threading, time, logging
from datetime import date, timedelta, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from .thumbnails import ThumbnailCache
from .projection import folder_projection
from .reviews import add_operation, materialized_events, operation_history, undo_operation
from .database import InventoryDatabase
from .places import search_places
from .workbench import compare_event_runs, event_assets
from .service import scan_library
from .analysis import analyze_database
from .scanner import MetadataExtractor
from .curation import curate_representatives
from .quality import QUALITY_VERSION, analyze_library
from .favorites import import_favorites

STATIC = Path(__file__).with_name("static")

class PhotoTripsServer(ThreadingHTTPServer):
    def __init__(self, address, database: Path, cache: Path, exiftool: Path | None = None):
        super().__init__(address, PhotoTripsHandler); self.database = database.resolve(); self.thumbnails = ThumbnailCache(cache.resolve()); self.exiftool=exiftool; self.job_lock=threading.Lock(); self.job={"state":"idle","stage":"idle","current":0,"total":0,"message":"Choose a photo folder to begin"}
    def update_job(self,**values):
        with self.job_lock:self.job.update(values)
    def job_snapshot(self):
        with self.job_lock:snapshot=dict(self.job)
        if snapshot.get("state")=="running" and snapshot.get("started_epoch"):snapshot["elapsed_seconds"]=round(time.time()-snapshot["started_epoch"],1)
        current_bytes=snapshot.get("current_bytes",0);elapsed=snapshot.get("elapsed_seconds",0);snapshot["throughput_mib_s"]=round(current_bytes/1048576/elapsed,2) if elapsed else 0
        return snapshot

class PhotoTripsHandler(BaseHTTPRequestHandler):
    server: PhotoTripsServer
    def log_message(self, format, *args): return
    def _send(self, status, body: bytes, content_type: str):
        self.send_response(status); self.send_header("Content-Type", content_type); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff"); self.end_headers(); self.wfile.write(body)
    def _json(self, value, status=200): self._send(status, json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8")
    def do_GET(self):
        parsed = urlparse(self.path); path = parsed.path
        if path == "/api/library": return self._library(parse_qs(parsed.query))
        if path == "/api/events": return self._events(parse_qs(parsed.query))
        if path == "/api/projection":
            query=parse_qs(parsed.query); run_id=int(query["run_id"][0]) if query.get("run_id") else None
            return self._json(folder_projection(self.server.database,run_id))
        if path == "/api/reviews": return self._reviews(parse_qs(parsed.query))
        if path == "/api/compare": return self._compare(parse_qs(parsed.query))
        if path == "/api/event-assets": return self._event_assets(parse_qs(parsed.query))
        if path == "/api/trip-route": return self._trip_route(parse_qs(parsed.query))
        if path == "/api/places/search": return self._place_search(parse_qs(parsed.query))
        if path == "/api/setup/status": return self._setup_status()
        if path.startswith("/api/thumbnails/"): return self._thumbnail(path.rsplit("/", 1)[-1])
        target = STATIC / ("index.html" if path == "/" else path.lstrip("/"))
        try:
            target = target.resolve(); target.relative_to(STATIC.resolve())
            if not target.is_file(): raise FileNotFoundError
            return self._send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or "application/octet-stream")
        except (FileNotFoundError, ValueError): return self._json({"error": "not found"}, 404)
    def do_POST(self):
        path=urlparse(self.path).path
        if path == "/api/reviews": return self._add_review()
        if path == "/api/reviews/undo": return self._undo_review()
        if path == "/api/index/start": return self._start_index()
        if path == "/api/analyze-range": return self._analyze_range()
        if path == "/api/quality/start": return self._start_quality()
        if path == "/api/favorites/start": return self._start_favorites()
        if path == "/api/story/preferences": return self._save_story_preferences()
        if path == "/api/assets/preferences": return self._save_asset_preferences()
        if path != "/api/events/correct": return self._json({"error":"not found"},404)
        try: payload=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0")))); event_id=int(payload["event_id"]); name=payload.get("confirmed_name"); excluded=1 if payload.get("excluded") else 0
        except (ValueError,KeyError,json.JSONDecodeError): return self._json({"error":"invalid request"},400)
        db=sqlite3.connect(self.server.database)
        try: db.execute("INSERT INTO event_corrections(event_id,confirmed_name,excluded) VALUES(?,?,?) ON CONFLICT(event_id) DO UPDATE SET confirmed_name=excluded.confirmed_name,excluded=excluded.excluded,updated_at=CURRENT_TIMESTAMP",(event_id,name,excluded)); db.commit()
        finally: db.close()
        return self._json({"saved":True,"event_id":event_id})
    def _setup_status(self):
        db=sqlite3.connect(self.server.database)
        try: scan=db.execute("SELECT id,source_root,started_at,completed FROM scans ORDER BY id DESC LIMIT 1").fetchone()
        finally:db.close()
        return self._json({"job":self.server.job_snapshot(),"latest_scan":{"id":scan[0],"source":scan[1],"started_at":scan[2],"completed":bool(scan[3])} if scan else None,"database":str(self.server.database)})
    def _start_index(self):
        try: payload=self._payload();source=Path(payload["source"]).resolve();consent=payload.get("read_only_consent") is True
        except (KeyError,TypeError,json.JSONDecodeError):return self._json({"error":"invalid request"},400)
        if not consent:return self._json({"error":"read-only consent is required"},400)
        if not source.is_dir():return self._json({"error":"folder not found"},400)
        if self.server.job_snapshot()["state"]=="running":return self._json({"error":"an indexing job is already running"},409)
        self.server.update_job(state="running",stage="starting",current=0,total=0,current_bytes=0,total_bytes=0,started_at=datetime.now(timezone.utc).isoformat(),started_epoch=time.time(),elapsed_seconds=0,message="Opening folder read-only",source=str(source),error=None,result=None)
        def work():
            logger=logging.getLogger("phototrips")
            try:
                logger.info("index started source=%s",source);result=scan_library(source,self.server.database,MetadataExtractor(str(self.server.exiftool)) if self.server.exiftool else None,progress=lambda **values:self.server.update_job(**values));self.server.update_job(state="complete",finished_at=datetime.now(timezone.utc).isoformat());logger.info("index complete source=%s assets=%s gib=%.2f elapsed_seconds=%.1f reused=%s processed=%s engine=%s gps_percent=%.1f",source,result["asset_count"],result["total_bytes"]/1073741824,result["elapsed_seconds"],result["reused_asset_count"],result["processed_asset_count"],result["extraction_engine"],result["gps_coverage_percent"])
            except Exception as error:self.server.update_job(state="failed",stage="failed",finished_at=datetime.now(timezone.utc).isoformat(),message="Indexing stopped safely",error=str(error));logger.exception("index failed source=%s",source)
        threading.Thread(target=work,name="phototrips-index",daemon=True).start();return self._json({"started":True},202)
    def _analyze_range(self):
        try:
            payload=self._payload();start=date.fromisoformat(payload["date_from"]);end=date.fromisoformat(payload["date_to"])
            if end<start:raise ValueError
        except (KeyError,ValueError,TypeError,json.JSONDecodeError):return self._json({"error":"valid start and end dates are required"},400)
        logger=logging.getLogger("phototrips"); logger.info("trip analysis started range=%s..%s",start,end)
        try:result=analyze_database(self.server.database,start.isoformat(),(end+timedelta(days=1)).isoformat())
        except (ValueError,OSError) as error:return self._json({"error":str(error)},400)
        except Exception:
            logger.exception("trip analysis failed range=%s..%s",start,end)
            return self._json({"error":"Trip analysis failed safely. See the PhotoTrips log for details."},500)
        logger.info("trip analysis complete run=%s located_assets=%s trips=%s",result["analysis_run_id"],result["located_asset_count"],result["trip_count"])
        return self._json(result,201)
    def _start_quality(self):
        if self.server.job_snapshot()["state"]=="running":return self._json({"error":"another library job is already running"},409)
        self.server.update_job(state="running",stage="quality",current=0,total=0,started_epoch=time.time(),elapsed_seconds=0,message="Preparing photo quality analysis",error=None,result=None)
        def work():
            try:
                result=analyze_library(self.server.database,self.server.thumbnails,progress=lambda **values:self.server.update_job(**values));self.server.update_job(state="complete",stage="quality-complete",result=result,message="Trip highlights improved")
            except Exception as error:
                logging.getLogger("phototrips").exception("quality analysis failed");self.server.update_job(state="failed",stage="failed",error=str(error),message="Quality analysis stopped safely")
        threading.Thread(target=work,name="phototrips-quality",daemon=True).start();return self._json({"started":True,"algorithm_version":QUALITY_VERSION},202)
    def _start_favorites(self):
        try:source=Path(self._payload()["source"]).resolve()
        except (KeyError,TypeError,json.JSONDecodeError):return self._json({"error":"choose a Favorites folder"},400)
        if not source.is_dir():return self._json({"error":"Favorites folder not found"},400)
        if self.server.job_snapshot()["state"]=="running":return self._json({"error":"another library job is already running"},409)
        self.server.update_job(state="running",stage="favorites",current=0,total=0,started_epoch=time.time(),elapsed_seconds=0,message="Preparing Favorites matching",error=None,result=None)
        def work():
            try:
                result=import_favorites(self.server.database,source,progress=lambda **values:self.server.update_job(**values));self.server.update_job(state="complete",stage="favorites-complete",result=result,message="Favorites imported")
            except Exception as error:
                logging.getLogger("phototrips").exception("favorites import failed");self.server.update_job(state="failed",stage="failed",error=str(error),message="Favorites import stopped safely")
        threading.Thread(target=work,name="phototrips-favorites",daemon=True).start();return self._json({"started":True},202)
    def _payload(self): return json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
    def _save_story_preferences(self):
        try:
            payload=self._payload();event_id=int(payload["event_id"]);cover=payload.get("cover_asset_id");cover=int(cover) if cover is not None else None
            values=[payload.get(key) for key in ("title","subtitle","note")]
            values=[value.strip() if isinstance(value,str) else None for value in values]
        except (KeyError,ValueError,TypeError,json.JSONDecodeError):return self._json({"error":"invalid story preferences"},400)
        db=sqlite3.connect(self.server.database)
        try:
            if not db.execute("SELECT 1 FROM events WHERE id=? AND parent_event_id IS NULL",(event_id,)).fetchone():return self._json({"error":"trip not found"},404)
            if cover is not None and not db.execute("SELECT 1 FROM event_assets WHERE event_id=? AND asset_id=?",(event_id,cover)).fetchone():return self._json({"error":"cover must belong to this trip"},400)
            db.execute("INSERT INTO story_preferences(event_id,title,subtitle,note,cover_asset_id) VALUES(?,?,?,?,?) ON CONFLICT(event_id) DO UPDATE SET title=excluded.title,subtitle=excluded.subtitle,note=excluded.note,cover_asset_id=excluded.cover_asset_id,updated_at=CURRENT_TIMESTAMP",(event_id,*values,cover));db.commit()
        finally:db.close()
        return self._json({"saved":True,"event_id":event_id})
    def _save_asset_preferences(self):
        try:payload=self._payload();asset_id=int(payload["asset_id"]);favorite=1 if payload.get("favorite") else 0;hidden=1 if payload.get("hidden_from_story") else 0
        except (KeyError,ValueError,TypeError,json.JSONDecodeError):return self._json({"error":"invalid photo preferences"},400)
        db=sqlite3.connect(self.server.database)
        try:
            asset=db.execute("SELECT sha256 FROM assets WHERE id=?",(asset_id,)).fetchone()
            if not asset:return self._json({"error":"photo not found"},404)
            matching=[row[0] for row in db.execute("SELECT id FROM assets WHERE sha256=?",(asset[0],))]
            db.executemany("INSERT INTO asset_preferences(asset_id,favorite,hidden_from_story) VALUES(?,?,?) ON CONFLICT(asset_id) DO UPDATE SET favorite=excluded.favorite,hidden_from_story=excluded.hidden_from_story,updated_at=CURRENT_TIMESTAMP",[(value,favorite,hidden) for value in matching]);db.commit()
        finally:db.close()
        return self._json({"saved":True,"asset_id":asset_id,"favorite":bool(favorite),"hidden_from_story":bool(hidden)})
    def _add_review(self):
        try:
            payload=self._payload(); run_id=int(payload["analysis_run_id"]); operation_type=payload["operation_type"]; operation_payload=payload["payload"]
            db=sqlite3.connect(self.server.database); operation_id=add_operation(db,run_id,operation_type,operation_payload)
        except (ValueError,KeyError,TypeError,json.JSONDecodeError) as error: return self._json({"error":str(error) or "invalid request"},400)
        finally:
            if 'db' in locals(): db.close()
        return self._json({"saved":True,"operation_id":operation_id},201)
    def _undo_review(self):
        try: payload=self._payload(); operation_id=int(payload["operation_id"]); db=sqlite3.connect(self.server.database); undone=undo_operation(db,operation_id)
        except (ValueError,KeyError,json.JSONDecodeError): return self._json({"error":"invalid request"},400)
        finally:
            if 'db' in locals(): db.close()
        return self._json({"undone":undone},200 if undone else 404)
    def _library(self, query):
        db = sqlite3.connect(self.server.database)
        try:
            db.row_factory = sqlite3.Row
            scan = db.execute("SELECT id, started_at, extraction_engine FROM scans WHERE completed=1 ORDER BY id DESC LIMIT 1").fetchone()
            if not scan: return self._json({"scan": None, "assets": []})
            limit = min(1000, max(1, int(query.get("limit", ["240"])[0]))); offset = max(0, int(query.get("offset", ["0"])[0]))
            total = db.execute("SELECT count(*) FROM assets WHERE scan_id=?", (scan["id"],)).fetchone()[0]
            total_gps = db.execute("SELECT count(*) FROM assets WHERE scan_id=? AND gps_latitude IS NOT NULL AND gps_longitude IS NOT NULL", (scan["id"],)).fetchone()[0]
            dates=db.execute("SELECT min(substr(capture_time_normalized,1,10)),max(substr(capture_time_normalized,1,10)) FROM assets WHERE scan_id=? AND timestamp_confidence>=.5",(scan["id"],)).fetchone()
            rows = db.execute("SELECT a.id,a.filename,a.media_type,a.capture_time_normalized,a.timestamp_confidence,a.gps_latitude,a.gps_longitude,a.metadata_quality_score,coalesce(p.favorite,0) favorite,coalesce(p.hidden_from_story,0) hidden_from_story FROM assets a LEFT JOIN asset_preferences p ON p.asset_id=a.id WHERE a.scan_id=? ORDER BY a.capture_time_normalized,a.id LIMIT ? OFFSET ?", (scan["id"], limit, offset)).fetchall()
            assets = [dict(row) | {"thumbnail_url": f"/api/thumbnails/{row['id']}"} for row in rows]
            return self._json({"scan": dict(scan), "assets": assets, "total_asset_count": total, "total_gps_count":total_gps,"date_min":dates[0],"date_max":dates[1], "offset": offset, "has_more": offset + len(assets) < total, "privacy": {"source_paths_exposed": False, "external_requests_required": False}})
        finally: db.close()
    def _thumbnail(self, asset_id: str):
        if not asset_id.isdigit(): return self._json({"error": "invalid asset"}, 400)
        db = sqlite3.connect(self.server.database)
        try:
            row = db.execute("SELECT source_path, sha256, media_type FROM assets WHERE id=? AND scan_id=(SELECT id FROM scans WHERE completed=1 ORDER BY id DESC LIMIT 1)", (int(asset_id),)).fetchone()
        finally: db.close()
        if not row: return self._json({"error": "not found"}, 404)
        if row[2] != "image": return self._send(200, self.server.thumbnails.get_or_create(Path("__video__"), row[1])[0], "image/svg+xml")
        data, mime = self.server.thumbnails.get_or_create(Path(row[0]), row[1]); return self._send(200, data, mime)
    def _events(self, query):
        db = sqlite3.connect(self.server.database); db.row_factory = sqlite3.Row
        try:
            runs = [dict(row) for row in db.execute("SELECT id,scan_id,algorithm_version,config_name,created_at FROM analysis_runs ORDER BY id DESC LIMIT 10")]
            if not runs: return self._json({"runs": [], "events": [], "reviews": []})
            selected=int(query.get("run_id",[runs[0]["id"]])[0]); rows=materialized_events(db,selected)
            for row in rows:
                row["evidence"] = json.loads(row.pop("evidence_json"))
                row["centroid_latitude"],row["centroid_longitude"]=None,None; row["gallery_urls"]=[]
                if isinstance(row["id"],int):
                    story=db.execute("SELECT title,subtitle,note,cover_asset_id FROM story_preferences WHERE event_id=?",(row["id"],)).fetchone()
                    row["story"]={"title":story[0],"subtitle":story[1],"note":story[2],"cover_asset_id":story[3]} if story else {"title":None,"subtitle":None,"note":None,"cover_asset_id":None}
                    geo=db.execute("SELECT avg(a.gps_latitude),avg(a.gps_longitude) FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.gps_latitude IS NOT NULL AND a.gps_longitude IS NOT NULL",(row["id"],)).fetchone()
                    row["centroid_latitude"],row["centroid_longitude"]=geo[0],geo[1]
                    observed=db.execute("SELECT min(a.capture_time_normalized),max(a.capture_time_normalized),count(DISTINCT substr(a.capture_time_normalized,1,10)) FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.capture_time_normalized IS NOT NULL",(row["id"],)).fetchone()
                    row["observed"]={"first":observed[0],"last":observed[1],"days_with_media":observed[2]}
                    candidates=[dict(asset) for asset in db.execute("SELECT a.id,a.filename,a.media_type,a.capture_time_normalized,a.sha256,a.width,a.height,a.software,a.metadata_quality_score,a.gps_latitude,coalesce(p.favorite,0) favorite,coalesce(p.hidden_from_story,0) hidden_from_story,q.sharpness,q.exposure,q.perceptual_hash FROM event_assets ea JOIN assets a ON a.id=ea.asset_id LEFT JOIN asset_preferences p ON p.asset_id=a.id LEFT JOIN asset_quality q ON q.sha256=a.sha256 AND q.algorithm_version=? WHERE ea.event_id=? ORDER BY a.capture_time_normalized,ea.asset_id",(QUALITY_VERSION,row["id"]))]
                    gallery=curate_representatives(candidates,12)
                    cover=next((candidate["id"] for candidate in candidates if story and candidate["id"]==story[3] and candidate["media_type"]=="image" and not candidate["hidden_from_story"]),None)
                    if cover is not None:
                        gallery=([cover]+[value for value in gallery if value!=cover])[:12]
                    if gallery:
                        row["gallery_asset_ids"]=gallery;row["gallery_urls"]=[f"/api/thumbnails/{asset_id}" for asset_id in gallery];row["thumbnail_url"]=f"/api/thumbnails/{cover}" if cover is not None else row["gallery_urls"][len(row["gallery_urls"])//2];row["curation"]={"method":"time-balanced-v1","local":True,"explainable":True}
                    else: row["thumbnail_url"]=None
            return self._json({"runs": runs, "selected_run_id":selected, "events": rows, "reviews":operation_history(db,selected)})
        finally: db.close()
    def _reviews(self, query):
        try: run_id=int(query["run_id"][0])
        except (KeyError,ValueError): return self._json({"error":"run_id is required"},400)
        db=sqlite3.connect(self.server.database)
        try: return self._json({"analysis_run_id":run_id,"operations":operation_history(db,run_id)})
        finally: db.close()
    def _compare(self, query):
        try: from_id=int(query["from"][0]); to_id=int(query["to"][0])
        except (KeyError,ValueError): return self._json({"error":"from and to are required"},400)
        db=sqlite3.connect(self.server.database)
        try:
            def summary(run_id):
                rows=materialized_events(db,run_id); roots=[row for row in rows if row["parent_event_id"] is None]
                return {"run_id":run_id,"event_count":len(rows),"journey_count":len(roots),"journeys":[{"name":row["display_name"],"start_time":row["start_time"],"end_time":row["end_time"],"asset_count":row["asset_count"]} for row in roots]}
            before,after=summary(from_id),summary(to_id); detail=compare_event_runs(db,from_id,to_id)
            return self._json({"from":before,"to":after,"delta":{"events":after["event_count"]-before["event_count"],"journeys":after["journey_count"]-before["journey_count"]},"event_diff":detail})
        finally: db.close()
    def _event_assets(self, query):
        try: event_id=int(query["event_id"][0]); boundary=query.get("boundary",[None])[0]; limit=int(query.get("limit",["80"])[0])
        except (KeyError,ValueError): return self._json({"error":"event_id is required"},400)
        db=sqlite3.connect(self.server.database)
        try:
            try:return self._json(event_assets(db,event_id,boundary,limit))
            except ValueError as error:return self._json({"error":str(error)},404)
        finally:db.close()
    def _trip_route(self, query):
        try:event_id=int(query["event_id"][0])
        except (KeyError,ValueError):return self._json({"error":"event_id is required"},400)
        db=sqlite3.connect(self.server.database)
        try:
            event=db.execute("SELECT id FROM events WHERE id=? AND parent_event_id IS NULL",(event_id,)).fetchone()
            if not event:return self._json({"error":"journey not found"},404)
            rows=db.execute("SELECT a.gps_latitude,a.gps_longitude,a.capture_time_normalized FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.gps_latitude IS NOT NULL AND a.gps_longitude IS NOT NULL ORDER BY a.capture_time_normalized,a.id",(event_id,)).fetchall()
            if len(rows)>400:
                indexes=sorted(set(round(i*(len(rows)-1)/399) for i in range(400)));rows=[rows[i] for i in indexes]
            points=[{"latitude":r[0],"longitude":r[1],"captured_at":r[2]} for r in rows]
            return self._json({"event_id":event_id,"point_count":len(points),"points":points,"privacy":{"network_requests":0}})
        finally:db.close()
    def _place_search(self, query):
        value=query.get("q",[""])[0]
        return self._json({"query":value,"network_requests":0,"places":search_places(self.server.database,value)})

def create_server(database: Path, cache: Path, host="127.0.0.1", port=0, exiftool: Path | None = None):
    migration = InventoryDatabase(database); migration.close()
    return PhotoTripsServer((host, port), database, cache, exiftool)

def serve(database: Path, cache: Path, host="127.0.0.1", port=8765):
    server = create_server(database, cache, host, port); print(f"PhotoTrips Phase 2: http://{host}:{server.server_port}")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
