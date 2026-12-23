import json, sqlite3, tempfile, threading, unittest
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image
from phototrips.scanner import MetadataExtractor
from phototrips.service import scan_library
from phototrips.thumbnails import ThumbnailCache
from phototrips.web import create_server
from phototrips.clustering import EventProposal
from phototrips.database import InventoryDatabase

class FakeExtractor(MetadataExtractor):
    def __init__(self): self.executable = "fake"; self.batch_size = 250
    def extract_batch(self, paths):
        return {str(p.resolve()): {"DateTimeOriginal": "2026:08:10 14:30:00", "GPSLatitude": 45.50, "GPSLongitude": -73.56, "Make": "Synthetic", "Model": "Fixture"} for p in paths}

class WebTests(unittest.TestCase):
    def test_thumbnail_is_cached_outside_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "source.jpg"; Image.new("RGB", (640, 480), "red").save(source)
            cache = ThumbnailCache(root / "cache"); data, mime = cache.get_or_create(source, "a" * 64)
            self.assertEqual("image/jpeg", mime); self.assertTrue(data.startswith(b"\xff\xd8")); self.assertEqual(1, len(list((root / "cache").glob("*.jpg"))))
    def test_read_only_library_api_hides_source_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); library = root / "library"; library.mkdir(); Image.new("RGB", (20, 20), "blue").save(library / "gps.jpg"); db = root / "library.db"
            scan_library(library, db, FakeExtractor()); server = create_server(db, root / "cache"); thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                with urlopen(f"http://127.0.0.1:{server.server_port}/api/library") as response: payload = json.load(response)
                self.assertEqual(1, len(payload["assets"])); self.assertNotIn("source_path", payload["assets"][0]); self.assertEqual(45.50, payload["assets"][0]["gps_latitude"]); self.assertFalse(payload["privacy"]["external_requests_required"])
                self.assertFalse(payload["privacy"]["source_paths_exposed"])
                self.assertEqual({"id","started_at","extraction_engine"},set(payload["scan"]))
                # Verify the entire serialized response excludes both the source
                # directory and the individual source file, even when JSON escapes
                # Windows path separators. Keep the internal DB source intact.
                source_dir=str(library.resolve())
                source_file=str((library/"gps.jpg").resolve())
                serialized=json.dumps(payload,ensure_ascii=False)
                self.assertNotIn(json.dumps(source_dir,ensure_ascii=False)[1:-1],serialized)
                self.assertNotIn(json.dumps(source_file,ensure_ascii=False)[1:-1],serialized)
                internal=sqlite3.connect(db)
                try:
                    self.assertEqual(source_dir,internal.execute("SELECT source_root FROM scans WHERE id=?",(payload["scan"]["id"],)).fetchone()[0])
                finally:internal.close()
                with urlopen(f"http://127.0.0.1:{server.server_port}/") as response: self.assertIn(b"PhotoTrips", response.read())
            finally: server.shutdown(); server.server_close(); thread.join()

    def test_events_include_memory_gallery_and_world_centroid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);library=root/"library";library.mkdir();Image.new("RGB",(20,20),"green").save(library/"trip.jpg");database=root/"library.db"
            scan_library(library,database,FakeExtractor());db=InventoryDatabase(database);scan_id=db.connection.execute("SELECT max(id) FROM scans").fetchone()[0];asset_id=db.connection.execute("SELECT min(id) FROM assets").fetchone()[0]
            db.save_analysis(scan_id,[EventProposal("travel_episode","Test trip",datetime(2026,8,10),datetime(2026,8,10),.9,["test"],[asset_id],"Canada")]);db.close()
            server=create_server(database,root/"cache");thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with urlopen(f"http://127.0.0.1:{server.server_port}/api/events") as response: event=json.load(response)["events"][0]
                self.assertEqual(45.50,event["centroid_latitude"]);self.assertEqual(-73.56,event["centroid_longitude"]);self.assertEqual(1,len(event["gallery_urls"]))
                with urlopen(f"http://127.0.0.1:{server.server_port}/api/trip-route?event_id={event['id']}") as response: route=json.load(response)
                self.assertEqual(1,route["point_count"]);self.assertEqual(0,route["privacy"]["network_requests"])
            finally:server.shutdown();server.server_close();thread.join()

    def test_story_and_photo_preferences_are_persistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);library=root/"library";library.mkdir();Image.new("RGB",(20,20),"purple").save(library/"favorite.jpg");database=root/"library.db"
            scan_library(library,database,FakeExtractor());db=InventoryDatabase(database);scan_id=db.connection.execute("SELECT max(id) FROM scans").fetchone()[0];asset_id=db.connection.execute("SELECT min(id) FROM assets").fetchone()[0]
            db.save_analysis(scan_id,[EventProposal("travel_episode","Proposed",datetime(2026,8,10),datetime(2026,8,10),.9,["test"],[asset_id],"Canada")]);event_id=db.connection.execute("SELECT min(id) FROM events").fetchone()[0];db.close()
            server=create_server(database,root/"cache");thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                def send(path,payload):
                    request=Request(f"http://127.0.0.1:{server.server_port}{path}",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
                    with urlopen(request) as response:return json.load(response)
                self.assertTrue(send("/api/assets/preferences",{"asset_id":asset_id,"favorite":True})["favorite"])
                self.assertTrue(send("/api/story/preferences",{"event_id":event_id,"title":"Our Montreal day","subtitle":"Summer","note":"Family time","cover_asset_id":asset_id})["saved"])
                with urlopen(f"http://127.0.0.1:{server.server_port}/api/events") as response:event=json.load(response)["events"][0]
                self.assertEqual("Our Montreal day",event["story"]["title"]);self.assertEqual(asset_id,event["story"]["cover_asset_id"]);self.assertEqual(asset_id,event["gallery_asset_ids"][0])
            finally:server.shutdown();server.server_close();thread.join()

    def test_manual_cover_respects_hide_preference_and_is_actual_thumbnail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);library=root/"library";library.mkdir()
            for index,color in enumerate(("red","green","blue")):
                Image.new("RGB",(20,20),color).save(library/f"synthetic-{index}.jpg")
            database=root/"library.db"
            scan_library(library,database,FakeExtractor())
            db=InventoryDatabase(database)
            scan_id=db.connection.execute("SELECT max(id) FROM scans").fetchone()[0]
            assets=[r[0] for r in db.connection.execute("SELECT id FROM assets ORDER BY id")]
            db.save_analysis(scan_id,[EventProposal("travel_episode","Synthetic",datetime(2026,8,10),datetime(2026,8,10),.9,["test"],assets,"Canada")])
            event_id=db.connection.execute("SELECT min(id) FROM events").fetchone()[0];db.close()
            server=create_server(database,root/"cache");thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                base=f"http://127.0.0.1:{server.server_port}"
                def send(path,payload):
                    request=Request(base+path,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
                    with urlopen(request) as response:return json.load(response)
                cover=assets[0]
                cover_url=f"/api/thumbnails/{cover}"
                self.assertTrue(send("/api/story/preferences",{"event_id":event_id,"cover_asset_id":cover})["saved"])
                with urlopen(base+"/api/events") as response:event=json.load(response)["events"][0]
                self.assertEqual(cover,event["gallery_asset_ids"][0])
                self.assertEqual(cover_url,event["thumbnail_url"])
                self.assertTrue(send("/api/assets/preferences",{"asset_id":cover,"hidden_from_story":True})["hidden_from_story"])
                with urlopen(base+"/api/events") as response:event=json.load(response)["events"][0]
                self.assertNotIn(cover,event["gallery_asset_ids"])
                self.assertNotEqual(cover_url,event["thumbnail_url"])
                self.assertEqual(cover,event["story"]["cover_asset_id"]) # retained preference can be restored by unhide
            finally:server.shutdown();server.server_close();thread.join()

    def test_story_preferences_follow_an_identical_reanalysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            database=Path(tmp)/"library.db";db=InventoryDatabase(database);scan_id=db.begin_scan(Path(tmp),"fixture")
            first=db.save_analysis(scan_id,[EventProposal("travel_episode","Stable trip",datetime(2026,8,10),datetime(2026,8,12),.9,["test"],[],"Canada")]);event_id=db.connection.execute("SELECT id FROM events WHERE analysis_run_id=?",(first,)).fetchone()[0]
            db.connection.execute("INSERT INTO story_preferences(event_id,title,note) VALUES(?,?,?)",(event_id,"My title","My note"));db.connection.commit()
            second=db.save_analysis(scan_id,[EventProposal("travel_episode","Stable trip",datetime(2026,8,10),datetime(2026,8,12),.9,["test"],[],"Canada")]);new_event=db.connection.execute("SELECT id FROM events WHERE analysis_run_id=?",(second,)).fetchone()[0]
            copied=db.connection.execute("SELECT title,note FROM story_preferences WHERE event_id=?",(new_event,)).fetchone();db.close()
            self.assertEqual(("My title","My note"),copied)

if __name__ == "__main__": unittest.main()
