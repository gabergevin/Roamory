import json, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path
from phototrips.clustering import LocatedAsset, default_montreal_config, detect_stays, propose_trips
from phototrips.database import InventoryDatabase
from phototrips.models import AssetRecord

BASE = datetime(2026, 7, 1, 9)
COORDS = {"Montréal": (45.5019, -73.5674), "Saint-Agathe-des-Monts": (46.0500, -74.2820), "Val-David": (46.0300, -74.2050), "Saint-Sauveur": (45.8950, -74.1600), "Madrid": (40.4168, -3.7038), "Barcelona": (41.3874, 2.1686), "Kraków": (50.0647, 19.9450), "Warsaw": (52.2297, 21.0122)}

def asset(asset_id, day, city, country, hour=9, region=None):
    lat, lon = COORDS[city]
    return LocatedAsset(asset_id, BASE + timedelta(days=day, hours=hour-9), lat, lon, country, region, city)

class ClusteringGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.golden = json.loads((Path(__file__).parent / "golden" / "phase3_hierarchy.json").read_text(encoding="utf-8"))

    def test_recurring_laurentides_visit_is_a_trip(self):
        observations = [asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Saint-Agathe-des-Monts", "Canada", region="Laurentides"), asset(3, 2, "Saint-Agathe-des-Monts", "Canada", region="Laurentides"), asset(4, 3, "Montréal", "Canada")]
        trips = propose_trips(observations, default_montreal_config())
        self.assertEqual(self.golden["laurentides"]["trip_names"], [t.proposed_name for t in trips]); self.assertIn("always a trip", " ".join(trips[0].evidence))

    def test_multi_country_trip_groups_country_then_city(self):
        observations = [asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Madrid", "Spain"), asset(3, 2, "Madrid", "Spain"), asset(4, 3, "Kraków", "Poland"), asset(5, 4, "Warsaw", "Poland"), asset(6, 5, "Montréal", "Canada")]
        trip = propose_trips(observations, default_montreal_config())[0]; expected = self.golden["multi_country"]
        self.assertEqual(expected["trip_names"], [trip.proposed_name]); self.assertEqual(expected["root_children"], [c.proposed_name for c in trip.children]); self.assertEqual(expected["poland_cities"], [c.proposed_name for c in trip.children[1].children])

    def test_single_country_trip_groups_directly_by_city(self):
        observations = [asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Madrid", "Spain"), asset(3, 2, "Barcelona", "Spain"), asset(4, 3, "Montréal", "Canada")]
        trip = propose_trips(observations, default_montreal_config())[0]; expected = self.golden["single_country"]
        self.assertEqual(expected["trip_names"], [trip.proposed_name]); self.assertEqual(expected["root_children"], [c.proposed_name for c in trip.children])

    def test_home_only_observations_do_not_create_trip(self):
        self.assertEqual([], propose_trips([asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Montréal", "Canada")], default_montreal_config()))

    def test_nearby_laurentides_towns_merge_to_region(self):
        observations = [asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Val-David", "Canada", region="Laurentides"), asset(3, 2, "Saint-Sauveur", "Canada", region="Laurentides"), asset(4, 3, "Montréal", "Canada")]
        trip = propose_trips(observations, default_montreal_config())[0]
        away_stay = detect_stays(observations, default_montreal_config())[1]
        self.assertEqual("Laurentides", trip.proposed_name); self.assertIn("preferred region", " ".join(away_stay.evidence))

    def test_long_unobserved_gap_splits_away_episodes(self):
        trips = propose_trips([asset(1, 0, "Madrid", "Spain"), asset(2, 20, "Madrid", "Spain")], default_montreal_config())
        self.assertEqual(2, len(trips))

    def test_two_week_scale_destination_blocks_become_separate_trips(self):
        observations=[LocatedAsset(day+1,BASE+timedelta(days=day),31.2304,121.4737,"China",None,"Shanghai") for day in range(9)]+[LocatedAsset(day+1,BASE+timedelta(days=day),13.7563,100.5018,"Thailand",None,"Bangkok") for day in range(9,18)]
        trips=propose_trips(observations,default_montreal_config())
        self.assertEqual(["China","Thailand"],[trip.proposed_name for trip in trips])

    def test_event_evidence_is_persisted_hierarchically(self):
        trips = propose_trips([asset(1, 0, "Montréal", "Canada"), asset(2, 1, "Madrid", "Spain"), asset(3, 2, "Montréal", "Canada")], default_montreal_config())
        with tempfile.TemporaryDirectory() as tmp:
            db = InventoryDatabase(Path(tmp, "events.db"))
            try:
                scan_id = db.begin_scan(Path(tmp), "synthetic")
                records = [AssetRecord(Path(tmp, f"{n}.jpg"), ".jpg", "image", 1, BASE.isoformat(), str(n) * 64, "synthetic", capture_time_normalized=(BASE + timedelta(days=n-1)).isoformat(), gps_latitude=COORDS[city][0], gps_longitude=COORDS[city][1]) for n, city in [(1, "Montréal"), (2, "Madrid"), (3, "Montréal")]]
                db.add_assets(scan_id, records); db.complete(scan_id); run_id = db.save_analysis(scan_id, trips)
                row = db.connection.execute("SELECT proposed_name, confidence, evidence_json FROM events WHERE analysis_run_id=?", (run_id,)).fetchone()
                self.assertEqual("Madrid", row[0]); self.assertGreater(row[1], 0.9); self.assertTrue(json.loads(row[2]))
            finally: db.close()

if __name__ == "__main__": unittest.main()
