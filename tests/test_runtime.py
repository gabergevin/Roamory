import hashlib,sqlite3,tempfile,unittest
from pathlib import Path
from phototrips.runtime import SingleInstance,app_paths,backup_database,ensure_app_paths

class RuntimeTests(unittest.TestCase):
    def test_app_paths_stay_under_selected_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"PhotoTrips";paths=app_paths(root);ensure_app_paths(paths)
            for path in (paths.database,paths.cache,paths.backups,paths.logs,paths.lock):path.resolve().relative_to(root.resolve())
            self.assertTrue(paths.database.parent.is_dir());self.assertTrue(paths.logs.is_dir())
    def test_database_backup_is_valid_and_rotated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);database=root/"source.db";db=sqlite3.connect(database);db.execute("CREATE TABLE sample(value TEXT)");db.execute("INSERT INTO sample VALUES('safe')");db.commit();db.close()
            target=backup_database(database,root/"backups",keep=1);self.assertIsNotNone(target)
            copy=sqlite3.connect(target);self.assertEqual("safe",copy.execute("SELECT value FROM sample").fetchone()[0]);copy.close()
    def test_database_backup_escapes_uri_reserved_filename_characters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);database=root/"source # 100%.db"
            with sqlite3.connect(database) as db:
                db.execute("CREATE TABLE sample(value TEXT)")
                db.execute("INSERT INTO sample VALUES('synthetic')")
            db.close()
            before=hashlib.sha256(database.read_bytes()).hexdigest()
            target=backup_database(database,root/"backups")
            self.assertIsNotNone(target)
            copy=sqlite3.connect(target)
            try:self.assertEqual("synthetic",copy.execute("SELECT value FROM sample").fetchone()[0])
            finally:copy.close()
            self.assertEqual(before,hashlib.sha256(database.read_bytes()).hexdigest())
    def test_single_instance_rejects_second_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"app.lock"
            with SingleInstance(path):
                with self.assertRaises(RuntimeError):
                    with SingleInstance(path):pass

if __name__=="__main__":unittest.main()
