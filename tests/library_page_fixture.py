"""Create a fresh, synthetic 241-file inventory only for pagination smoke tests."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from PIL import Image
from phototrips.scanner import MetadataExtractor
from phototrips.service import scan_library
from phototrips.web import create_server

class PageFixtureExtractor(MetadataExtractor):
    def __init__(self):
        self.executable = "synthetic"
        self.batch_size = 250

    def extract_batch(self, paths):
        start = datetime(2026, 1, 1, 10)
        return {
            str(path.resolve()): {
                "DateTimeOriginal": (start + timedelta(minutes=int(path.stem.split("-")[1]))).strftime("%Y:%m:%d %H:%M:%S"),
                "Make": "Synthetic", "Model": "PageFixture",
            }
            for path in paths
        }

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("port",type=int)
    args=parser.parse_args()
    if not args.root.is_dir() or any(args.root.iterdir()):
        raise ValueError("Destination must be a fresh, empty directory.")
    media=args.root/"synthetic-media"
    media.mkdir()
    for i in range(1,242):
        Image.new("RGB",(80,60),(i,60,180)).save(media/f"fixture-{i:03d}.jpg")
    database=args.root/"fixture.db"
    scan_library(media,database,PageFixtureExtractor())
    server=create_server(database,args.root/"cache",port=args.port)
    print("Roamory synthetic demo: http://127.0.0.1:"+str(server.server_port),flush=True)
    try:server.serve_forever()
    finally:server.server_close()
