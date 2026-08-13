import json, sqlite3, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from phototrips.clustering import EventProposal
from phototrips.database import InventoryDatabase
from phototrips.inference import infer_missing_locations
from phototrips.models import AssetRecord
from phototrips.places import resolve_local

class InferenceTests(unittest.TestCase):
    def test_local_gazetteer_resolves_backtest_stays(self):
        self.assertEqual("Prague", resolve_local(50.0885, 14.424).city)
        self.assertEqual("Vienna", resolve_local(48.2066, 16.3707).city)
        self.assertEqual("Budapest", resolve_local(47.5001, 19.0514).city)

    def test_interpolates_missing_asset_between_close_anchors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "inference.db"); db = InventoryDatabase(path); scan = db.begin_scan(Path(tmp), "synthetic"); base = datetime(2026,1,1,10)
            records=[]
            for n,minute,gps in [(1,0,(40.0,-3.0)),(2,5,(None,None)),(3,10,(40.01,-3.01))]:
                records.append(AssetRecord(Path(tmp,f"{n}.jpg"),".jpg","image",1,base.isoformat(),str(n)*64,"synthetic",capture_time_normalized=(base+timedelta(minutes=minute)).isoformat(),gps_latitude=gps[0],gps_longitude=gps[1]))
            db.add_assets(scan,records); db.complete(scan); proposal=EventProposal("travel_episode","Test",base,base+timedelta(minutes=10),.9,["test"],[1,2,3]); db.save_analysis(scan,[proposal]); db.close()
            result=infer_missing_locations(path)
            self.assertEqual(1,result["inferred_count"])
            conn=sqlite3.connect(path); row=conn.execute("SELECT method,confidence,evidence_json FROM asset_location_inferences WHERE asset_id=2").fetchone(); conn.close()
            self.assertEqual("INFERRED_TEMPORAL",row[0]); self.assertEqual(.95,row[1]); self.assertIn("anchors",json.loads(row[2])[0])

if __name__ == "__main__": unittest.main()
