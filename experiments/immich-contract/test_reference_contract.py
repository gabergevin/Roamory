"""Contract tests on invented DTO files, not a claim of actual Immich interoperability."""
import json,unittest
from dataclasses import asdict
from pathlib import Path
from reference_contract import map_asset,merge_snapshot,allowed_read

FIXTURES=Path(__file__).parent/"fixtures"
def pages():return json.loads((FIXTURES/"catalog.json").read_text(encoding="utf-8"))
A="10000000-0000-4000-8000-000000000001"
B="10000000-0000-4000-8000-000000000002"

class ContractTests(unittest.TestCase):
    def test_paged_retry_is_idempotent_and_preserves_identity(self):
        state=merge_snapshot([],"fixture_account",pages(),complete=True)
        self.assertEqual(2,len(state))
        self.assertEqual({A,B},{r.asset_id for r in state})
        self.assertEqual(state,merge_snapshot(state,"fixture_account",pages(),complete=True))
        # same UUID in another account/scope remains a separate reference
        other=merge_snapshot(state,"another_account",pages()[:1],complete=False)
        self.assertEqual(4,len(other))

    def test_minimum_metadata_keeps_unknowns_and_no_private_fields(self):
        mapped=merge_snapshot([],"fixture_account",pages(),complete=True)
        first=next(r for r in mapped if r.asset_id==A)
        second=next(r for r in mapped if r.asset_id==B)
        self.assertEqual((None,None), (first.latitude,first.longitude))
        self.assertEqual((None,None),(second.latitude,second.longitude))
        self.assertIsNone(second.favorite_source)
        self.assertEqual("unknown",second.availability)
        encoded=json.dumps([asdict(r) for r in mapped])
        for key in ("originalPath","originalFileName","people","checksum","token","fake-server-path"):
            self.assertNotIn(key,encoded)

    def test_partial_page_does_not_mark_absence_and_complete_does_not_delete(self):
        state=merge_snapshot([],"fixture_account",pages(),complete=True)
        subset=[{"assets":{"items":[pages()[0]["assets"]["items"][0]]}}]
        partial=merge_snapshot(state,"fixture_account",subset,complete=False)
        self.assertEqual("unknown",next(r for r in partial if r.asset_id==B).availability)
        complete=merge_snapshot(state,"fixture_account",subset,complete=True)
        self.assertEqual(2,len(complete))
        self.assertEqual("not_in_listing",next(r for r in complete if r.asset_id==B).availability)

    def test_no_original_or_write_routes_are_allowed(self):
        self.assertTrue(allowed_read("POST","/api/search/metadata"))
        self.assertTrue(allowed_read("GET","/api/assets/"+A))
        self.assertTrue(allowed_read("GET","/api/assets/"+A+"/thumbnail",{"size":"thumbnail"}))
        for method,path,query in [
            ("DELETE","/api/assets/"+A,None),
            ("PATCH","/api/assets/"+A,None),
            ("POST","/api/assets",None),
            ("POST","/api/albums",None),
            ("GET","/api/assets/"+A+"/original",None),
            ("GET","/api/assets/"+A+"/thumbnail",{"size":"fullsize"}),
            ("GET","https://other-host/api/assets/"+A,None),
        ]:
            self.assertFalse(allowed_read(method,path,query))
    def test_unknown_scope_and_invalid_id_rejected(self):
        item=pages()[0]["assets"]["items"][0]
        with self.assertRaises(ValueError):map_asset("https://bad",item)
        with self.assertRaises(ValueError):map_asset("fixture_account",item|{"id":"not-an-id"})

if __name__=="__main__":unittest.main()
