import io, json, sqlite3, tempfile, unittest
from pathlib import Path
from phototrips.geocoding import NominatimGeocoder
from phototrips.places import GEOGRAPHIC_AREAS, load_world_places, resolve_local

class Response(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self,*args): self.close()

class GeocodingTests(unittest.TestCase):
    def test_bundled_world_gazetteer_resolves_doha_offline(self):
        place=resolve_local(25.37,51.55,load_world_places())
        self.assertIsNotNone(place);self.assertEqual("Doha",place.city);self.assertEqual("Qatar",place.country)

    def test_remote_water_coordinate_uses_honest_geographic_area(self):
        place=resolve_local(49.2817,-63.2364,GEOGRAPHIC_AREAS+load_world_places())
        self.assertEqual("Gulf of St. Lawrence",place.city);self.assertEqual("Canada",place.country)

    def test_rounds_coordinates_parses_and_reuses_cache(self):
        calls=[]
        payload={"display_name":"Prague, Czechia","address":{"city":"Prague","state":"Prague","country":"Czechia"}}
        def opener(request,timeout): calls.append(request.full_url); return Response(json.dumps(payload).encode())
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp,"geo.db"); geo=NominatimGeocoder(db,delay_seconds=0,opener=opener)
            first,cached1=geo.reverse(50.08851,14.42401); second,cached2=geo.reverse(50.08852,14.42399)
            self.assertFalse(cached1); self.assertTrue(cached2); self.assertEqual(1,len(calls)); self.assertIn("lat=50.089",calls[0]); self.assertEqual("Prague",first.city); self.assertEqual(first,second)
            conn=sqlite3.connect(db)
            try: self.assertEqual(1,conn.execute("SELECT count(*) FROM reverse_geocode_cache").fetchone()[0])
            finally: conn.close()

if __name__ == "__main__": unittest.main()
