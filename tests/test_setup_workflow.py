import sqlite3,tempfile,unittest
from pathlib import Path
from PIL import Image
from phototrips.analysis import analyze_database
from phototrips.scanner import MetadataExtractor
from phototrips.service import scan_library

class FixtureExtractor(MetadataExtractor):
    def __init__(self):self.executable="fixture";self.batch_size=2
    def extract_batch(self,paths):
        values=[("2025:04:03 10:00:00",50.0755,14.4378),("2025:04:04 10:00:00",50.0755,14.4378),("2025:05:01 10:00:00",45.5019,-73.5674)]
        return {str(path.resolve()):{"DateTimeOriginal":values[int(path.stem[1:])][0],"GPSLatitude":values[int(path.stem[1:])][1],"GPSLongitude":values[int(path.stem[1:])][2]} for path in paths}
class SetupWorkflowTests(unittest.TestCase):
    def test_index_progress_and_date_scoped_analysis(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);photos=root/"photos";photos.mkdir()
            for index in range(3):Image.new("RGB",(8,8),(index*50,0,0)).save(photos/f"p{index}.jpg")
            updates=[];database=root/"library.db";result=scan_library(photos,database,FixtureExtractor(),progress=lambda **value:updates.append(value))
            self.assertEqual(3,result["asset_count"]);self.assertEqual("complete",updates[-1]["stage"]);self.assertEqual(3,updates[-1]["current"]);self.assertGreater(updates[-1]["total_bytes"],0);self.assertGreaterEqual(updates[-1]["elapsed_seconds"],0)
            analysis=analyze_database(database,"2025-04-01","2025-04-30")
            self.assertEqual(2,analysis["located_asset_count"]);self.assertEqual("2025-04-01",analysis["date_from"])

    def test_analysis_accepts_mixed_timezone_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);photos=root/"photos";photos.mkdir()
            for index in range(3):Image.new("RGB",(8,8)).save(photos/f"p{index}.jpg")
            database=root/"library.db";scan_library(photos,database,FixtureExtractor())
            db=sqlite3.connect(database)
            db.execute("UPDATE assets SET capture_time_normalized='2025-04-03T10:00:00+00:00' WHERE id=(SELECT min(id) FROM assets)");db.commit();db.close()
            result=analyze_database(database,"2025-04-01","2025-05-02")
            self.assertEqual(3,result["located_asset_count"])

if __name__=="__main__":unittest.main()
