import sqlite3, tempfile, unittest
from pathlib import Path

from phototrips.database import InventoryDatabase
from phototrips.projection import folder_projection
from phototrips.reviews import add_operation, materialized_events, undo_operation


class ReviewOperationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.path = Path(self.temp.name) / "review.db"
        inventory = InventoryDatabase(self.path); db = inventory.connection
        scan = db.execute("INSERT INTO scans(source_root,extraction_engine,completed) VALUES('fixture','fake',1)").lastrowid
        self.run = db.execute("INSERT INTO analysis_runs(scan_id,algorithm_version,config_name) VALUES(?,'test','test')", (scan,)).lastrowid
        self.root = self._event(db, None, "trip", "Europe", "2025-04-01T00:00:00", "2025-04-10T00:00:00")
        self.prague = self._event(db, self.root, "stay", "Prague", "2025-04-01T00:00:00", "2025-04-04T00:00:00")
        self.vienna = self._event(db, self.root, "stay", "Vienna", "2025-04-05T00:00:00", "2025-04-09T00:00:00")
        db.commit(); inventory.close(); self.db = sqlite3.connect(self.path)
    def tearDown(self): self.db.close(); self.temp.cleanup()
    def _event(self, db, parent, kind, name, start, end):
        return db.execute("INSERT INTO events(analysis_run_id,parent_event_id,event_type,proposed_name,start_time,end_time,confidence,evidence_json) VALUES(?,?,?,?,?,?,.9,'[]')", (self.run,parent,kind,name,start,end)).lastrowid
    def test_merge_is_materialized_and_undoable(self):
        operation = add_operation(self.db, self.run, "merge", {"event_ids":[self.prague,self.vienna],"name":"Central Europe"})
        stays=[event for event in materialized_events(self.db,self.run) if event["event_type"]=="stay"]
        self.assertEqual(1,len(stays)); self.assertEqual("Central Europe",stays[0]["display_name"])
        self.assertTrue(undo_operation(self.db,operation)); self.assertEqual(2,len([event for event in materialized_events(self.db,self.run) if event["event_type"]=="stay"]))
    def test_split_creates_two_virtual_leaf_events(self):
        add_operation(self.db,self.run,"split",{"event_id":self.prague,"split_time":"2025-04-02T12:00:00","first_name":"Old Town","second_name":"New Town"})
        stays=[event for event in materialized_events(self.db,self.run) if event["event_type"]=="stay"]
        self.assertEqual(["Old Town","New Town","Vienna"],[event["display_name"] for event in stays])
        self.assertTrue(all(event.get("synthetic") for event in stays[:2]))
    def test_location_and_rename_flow_into_projection(self):
        add_operation(self.db,self.run,"location",{"event_id":self.prague,"country":"Czechia","city":"Praha","name":"Praha"})
        add_operation(self.db,self.run,"rename",{"event_id":self.root,"name":"Spring in Europe"})
        projection=folder_projection(self.path,self.run)
        self.assertEqual(["Trips","Montreal","Laurentides"],[folder["name"] for folder in projection["folders"]])
        self.assertIn("Spring in Europe",projection["folders"][0]["children"][0]["name"])
        self.assertEqual("Praha",projection["folders"][0]["children"][0]["children"][0]["name"])
    def test_merge_rejects_non_siblings(self):
        with self.assertRaises(ValueError): add_operation(self.db,self.run,"merge",{"event_ids":[self.root,self.prague]})


if __name__ == "__main__": unittest.main()
