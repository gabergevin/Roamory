import copy, hashlib, json, unittest
from pathlib import Path
from model import analyse

class FreshModel(unittest.TestCase):
    def setUp(self):
        self.path=Path(__file__).with_name("fixture.json")
        self.data=json.loads(self.path.read_text(encoding="utf-8-sig"))
    def test_trips_same_place_separated(self):
        r=analyse(self.data); self.assertEqual(len(r["groups"]),2)
        self.assertEqual([g["ids"] for g in r["groups"]],[[2,4,5,6],[8,9]])
        self.assertEqual([x["name"] for x in r["groups"][0]["chapters"]],["Madrid","Barcelone"])
    def test_uncertain_no_invented_location(self):
        r=analyse(self.data);self.assertEqual([q["id"] for q in r["groups"][0]["suggestions"]],[3])
        self.assertEqual({q["id"] for q in r["unresolved"]},{11,12,13})
        self.assertIsNone(next(x for x in r["items"] if x["id"]==3)["lat"])
    def test_duplicates_partition_and_non_mutation(self):
        original=copy.deepcopy(self.data); digest=hashlib.sha256(self.path.read_bytes()).digest()
        r=analyse(self.data)
        ids=[i for g in r["groups"] for i in g["ids"]]+[q["id"] for g in r["groups"] for q in g["suggestions"]]+[q["id"] for q in r["unresolved"]]+[q["id"] for q in r["duplicates"]]+r["home_ids"]
        self.assertEqual(sorted(ids),list(range(1,14)));self.assertEqual(r["duplicates"],[{"id":10,"of":4}])
        self.assertEqual(self.data,original);self.assertEqual(hashlib.sha256(self.path.read_bytes()).digest(),digest)
    def test_shared_agent_fixture_matches_existing_engine(self):
        from datetime import datetime,timedelta,timezone
        from phototrips.clustering import LocatedAsset, default_montreal_config, propose_trips
        places={"home":(45.5019,-73.5674,"Canada","Montreal"),"madrid":(40.4168,-3.7038,"Spain","Madrid"),"barcelona":(41.3874,2.1686,"Spain","Barcelona")}
        samples=[(1,0,"home"),(2,1,"madrid"),(3,2,"madrid"),(4,3,"barcelona"),(5,4,"home"),(6,20,"madrid"),(7,21,"madrid")]
        base=datetime(2026,7,1,9,tzinfo=timezone.utc); rows=[]; assets=[]
        for i,day,place in samples:
            lat,lon,country,city=places[place]; dt=base+timedelta(days=day)
            rows.append({"id":i,"name":f"fixture-{i}.jpg","hash":f"synthetic-{i}","date":dt.isoformat(),"lat":lat,"lon":lon,"city":city,"country":country})
            assets.append(LocatedAsset(i,dt,lat,lon,country,None,city))
        old=propose_trips(assets,default_montreal_config())
        new=analyse({"home":{"name":"home-public-coarse","lat":places["home"][0],"lon":places["home"][1]},"items":rows})
        self.assertEqual([e.asset_ids for e in old],[[2,3,4],[6,7]])
        self.assertEqual([g["ids"] for g in new["groups"]],[e.asset_ids for e in old])
        self.assertEqual([c["name"] for c in new["groups"][0]["chapters"]],["Madrid","Barcelona"])
    def test_repeatable(self):
        self.assertEqual(analyse(self.data),analyse(self.data))

if __name__=="__main__":unittest.main()
