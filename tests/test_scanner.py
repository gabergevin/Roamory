import sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from phototrips.scanner import build_record
from phototrips.sample_library import generate_sample_library
from phototrips.scanner import MetadataExtractor, _select_timestamp, discover_media, sha256_file
from phototrips.service import scan_library

class ScannerTests(unittest.TestCase):
    def test_discovery_is_recursive_and_classifies_unsupported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); generate_sample_library(root); media, unsupported = discover_media(root)
            self.assertEqual(4, len(media)); self.assertEqual(["README.txt"], [p.name for p in unsupported])
    def test_filename_timestamp_precedes_filesystem_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "IMG_20260702_153045.jpg"); path.write_bytes(b"x")
            value, source, confidence = _select_timestamp({}, path)
            self.assertEqual("2026-07-02T15:30:45", value); self.assertEqual("filename", source); self.assertEqual(0.55, confidence)
    def test_hash_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "a.jpg"); path.write_bytes(b"same")
            self.assertEqual(sha256_file(path), sha256_file(path))
    def test_scan_populates_sqlite_and_finds_exact_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "library"); generate_sample_library(root); db = Path(tmp, "inventory.db")
            result = scan_library(root, db, MetadataExtractor(executable=None))
            self.assertEqual(4, result["asset_count"]); self.assertEqual(3, result["image_count"]); self.assertEqual(1, result["video_count"]); self.assertEqual(2, result["duplicate_asset_count"]); self.assertEqual(1, result["unsupported_count"])
            conn = sqlite3.connect(db)
            try: self.assertEqual(4, conn.execute("SELECT count(*) FROM assets").fetchone()[0])
            finally: conn.close()
    def test_scanner_does_not_modify_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "library"); files = generate_sample_library(root); before = {p: (p.stat().st_size, p.stat().st_mtime_ns, sha256_file(p)) for p in files}
            scan_library(root, Path(tmp, "inventory.db"), MetadataExtractor(executable=None))
            after = {p: (p.stat().st_size, p.stat().st_mtime_ns, sha256_file(p)) for p in files}; self.assertEqual(before, after)

    def test_second_scan_reuses_unchanged_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "library"); generate_sample_library(root); db = Path(tmp, "inventory.db"); extractor = MetadataExtractor(executable=None)
            first = scan_library(root, db, extractor); second = scan_library(root, db, extractor)
            self.assertEqual(0, first["reused_asset_count"]); self.assertEqual(4, second["reused_asset_count"]); self.assertEqual(0, second["processed_asset_count"])

    def test_exiftool_batches_are_bounded(self):
        extractor = MetadataExtractor(executable="exiftool-test", batch_size=250)
        completed = type("Result", (), {"returncode": 0, "stdout": "[]", "stderr": ""})()
        batch_counts = []
        def execute(command, **kwargs):
            argument_file = Path(command[command.index("-@") + 1]); batch_counts.append(len(argument_file.read_text(encoding="utf-8").splitlines())); return completed
        with patch("phototrips.scanner.subprocess.run", side_effect=execute) as run:
            extractor.extract_batch([Path(f"image-{n}.jpg") for n in range(501)])
        self.assertEqual(3, run.call_count)
        self.assertEqual([250, 250, 1], batch_counts); self.assertIn("filename=UTF8", run.call_args_list[0].args[0])

    def test_interrupted_scan_preserves_checkpoints_for_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp,"library"); root.mkdir(); [Path(root,f"{n:02}.jpg").write_bytes(str(n).encode()) for n in range(26)]; db_path=Path(tmp,"resume.db"); calls=0
            def interrupted(path,meta,engine):
                nonlocal calls; calls+=1
                if calls==26: raise RuntimeError("synthetic interruption")
                return build_record(path,meta,engine)
            with patch("phototrips.service.build_record",side_effect=interrupted):
                with self.assertRaises(RuntimeError): scan_library(root,db_path,MetadataExtractor(executable=None))
            conn=sqlite3.connect(db_path)
            try: self.assertEqual(25,conn.execute("SELECT count(*) FROM asset_cache").fetchone()[0]); self.assertEqual(0,conn.execute("SELECT completed FROM scans ORDER BY id DESC LIMIT 1").fetchone()[0])
            finally: conn.close()

    def test_live_photo_pair_is_grouped_logically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp,"library"); root.mkdir(); (root/"IMG_1000.jpg").write_bytes(b"image"); (root/"IMG_1000.mov").write_bytes(b"motion"); result=scan_library(root,Path(tmp,"pairs.db"),MetadataExtractor(executable=None)); self.assertEqual(1,result["live_photo_groups"])

if __name__ == "__main__": unittest.main()
