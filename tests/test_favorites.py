import tempfile
import unittest
from pathlib import Path

from phototrips.database import InventoryDatabase
from phototrips.favorites import import_favorites
from phototrips.models import AssetRecord


class FavoritesTests(unittest.TestCase):
    def test_exact_copy_marks_existing_asset_and_reuses_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);library=root/"library";favorites=root/"favorites";library.mkdir();favorites.mkdir()
            original=library/"IMG_1.jpg";original.write_bytes(b"favorite bytes");copy=favorites/"renamed.jpg";copy.write_bytes(original.read_bytes())
            from phototrips.scanner import sha256_file
            db=InventoryDatabase(root/"library.db");scan=db.begin_scan(library,"fixture");record=AssetRecord(original,".jpg","image",original.stat().st_size,"now",sha256_file(original),"fixture");db.add_assets(scan,[record]);db.complete(scan);db.close()
            first=import_favorites(root/"library.db",favorites);second=import_favorites(root/"library.db",favorites)
            db=InventoryDatabase(root/"library.db");favorite=db.connection.execute("SELECT favorite FROM asset_preferences").fetchone()[0];db.close()
            self.assertEqual(1,favorite);self.assertEqual(1,first["matched_files"]);self.assertEqual(0,first["unmatched_files"]);self.assertEqual(1,second["reused_fingerprints"])

    def test_unmatched_file_is_reported_without_creating_asset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);library=root/"library";favorites=root/"favorites";library.mkdir();favorites.mkdir();(favorites/"new.jpg").write_bytes(b"not indexed")
            db=InventoryDatabase(root/"library.db");scan=db.begin_scan(library,"fixture");db.complete(scan);db.close()
            result=import_favorites(root/"library.db",favorites)
            self.assertEqual(1,result["unmatched_files"]);self.assertEqual(0,result["matched_library_assets"])


if __name__=="__main__":unittest.main()
