import sqlite3,tempfile,unittest
from pathlib import Path
from phototrips.database import InventoryDatabase
from phototrips.places import search_places
from phototrips.workbench import compare_event_runs,event_assets

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"w.db";inventory=InventoryDatabase(self.path);self.db=inventory.connection
        self.scan=self.db.execute("INSERT INTO scans(source_root,extraction_engine,completed) VALUES('x','fake',1)").lastrowid
    def tearDown(self):self.db.close();self.tmp.cleanup()
    def make_run(self,name="Europe"):
        run=self.db.execute("INSERT INTO analysis_runs(scan_id,algorithm_version,config_name) VALUES(?,'x','x')",(self.scan,)).lastrowid
        event=self.db.execute("INSERT INTO events(analysis_run_id,event_type,proposed_name,start_time,end_time,confidence,evidence_json) VALUES(?,'trip',?,'2025-04-01T00:00:00','2025-04-03T00:00:00',.9,'[]')",(run,name)).lastrowid
        self.db.commit();return run,event
    def test_offline_place_search_includes_laurentides(self):
        result=search_places(self.path,"saint-agathe")
        self.assertEqual("Saint-Agathe-des-Monts",result[0]["city"]);self.assertEqual("offline_cache",result[0]["source"])
    def test_event_assets_are_partitioned_around_boundary(self):
        run,event=self.make_run()
        for index,time in enumerate(("2025-04-01T10:00:00","2025-04-02T10:00:00"),1):
            asset=self.db.execute("INSERT INTO assets(scan_id,source_path,filename,extension,media_type,file_size,modified_time,sha256,extraction_engine,timestamp_confidence,metadata_quality_score,raw_metadata_json,capture_time_normalized) VALUES(?,?,?,?,?,1,'x',?,'fake',1,1,'{}',?)",(self.scan,f'x{index}',f'x{index}.jpg','.jpg','image',str(index)*64,time)).lastrowid
            self.db.execute("INSERT INTO event_assets VALUES(?,?,.9,'[]')",(event,asset))
        self.db.commit();result=event_assets(self.db,event,"2025-04-02T00:00:00")
        self.assertEqual((1,1),(result["before_count"],result["after_count"]))
    def test_event_diff_reports_renamed_match(self):
        before,_=self.make_run("Europe");after,_=self.make_run("Europe 2025");result=compare_event_runs(self.db,before,after)
        self.assertEqual(1,result["counts"]["changed"]);self.assertIn("display_name",result["changes"][0]["changed_fields"])

if __name__=="__main__":unittest.main()
