"""Synthetic-only globe fixture. Does not open personal photos or an existing DB."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from PIL import Image, ImageDraw
from phototrips.scanner import MetadataExtractor
from phototrips.service import scan_library
from phototrips.clustering import EventProposal
from phototrips.database import InventoryDatabase
from phototrips.web import create_server

POINTS = [
    ("Paris", 48.8566, 2.3522),
    ("Paris", 48.8600, 2.3400),
    ("Dijon", 47.3220, 5.0415),
    ("Lyon", 45.7640, 4.8357),
    ("Lyon", 45.7500, 4.8500),
    ("Avignon", 43.9493, 4.8055),
    ("Marseille", 43.2965, 5.3698),
    ("Nice", 43.7102, 7.2620),
    ("Amsterdam", 52.3676, 4.9041),
]
START = datetime(2026, 6, 1, 9)

class SyntheticExtractor(MetadataExtractor):
    def __init__(self):
        self.executable = "synthetic"
        self.batch_size = 250
    def extract_batch(self, paths):
        result = {}
        for path in paths:
            i = int(path.stem.split("-")[1])
            _,lat,lon = POINTS[i]
            result[str(path.resolve())] = {
                "DateTimeOriginal": (START + timedelta(hours=i*23)).strftime("%Y:%m:%d %H:%M:%S"),
                "GPSLatitude": lat, "GPSLongitude": lon, "Make": "Synthetic", "Model": "Fixture",
            }
        return result

def make_fixture(root: Path):
    if not root.is_dir() or any(root.iterdir()):
        raise ValueError("Destination must exist and be empty (use a new temp directory).")
    media = root/"synthetic-media"
    media.mkdir()
    for i,(place,_,_) in enumerate(POINTS):
        img = Image.new("RGB",(720,440),(220-i*4,231-i*3,233-i*3))
        d = ImageDraw.Draw(img)
        d.rectangle((0,310,720,440),fill=(24,53,73))
        d.polygon([(0,315),(190,90+i*8),(360,315)],fill=(105,149,145))
        d.polygon([(240,315),(450,125+i*5),(720,315)],fill=(68,110,125))
        d.ellipse((535,45,630,140),fill=(246,205,133))
        d.text((25,330),f"FICTIONAL TRAVEL POSTCARD  /  {place.upper()}",fill="white")
        d.text((25,365),"Synthetic fixture - not a personal photo",fill="white")
        img.save(media/f"demo-{i:02d}-{place}.jpg",quality=90)
    database = root/"fixture.db"
    scan_library(media,database,SyntheticExtractor())
    db=InventoryDatabase(database)
    scan_id=db.connection.execute("SELECT max(id) FROM scans").fetchone()[0]
    ids=[x[0] for x in db.connection.execute("SELECT id FROM assets ORDER BY filename")]
    journey=EventProposal("travel_episode","Fictional France journey",START,START+timedelta(hours=7*23),1.0,["Synthetic route for UI testing"],ids[:8],"France")
    one=EventProposal("travel_episode","Fictional Amsterdam day",START+timedelta(hours=8*23),START+timedelta(hours=8*23),1.0,["Single recorded location fixture"],ids[8:],"Netherlands")
    db.save_analysis(scan_id,[journey,one],config_name="synthetic-test")
    db.close()
    return database

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("port",type=int)
    args=parser.parse_args()
    database=make_fixture(args.root)
    server=create_server(database,args.root/"cache",port=args.port)
    print("Roamory synthetic demo: http://127.0.0.1:"+str(server.server_port),flush=True)
    try:server.serve_forever()
    finally:server.server_close()
