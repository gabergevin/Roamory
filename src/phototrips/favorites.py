"""Import a folder/album of favorites without creating duplicate memories."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from .scanner import discover_media, sha256_file


def import_favorites(database: Path, source: Path, progress=None) -> dict:
    source = source.resolve()
    if not source.is_dir():
        raise ValueError("Favorites folder not found")
    media, _ = discover_media(source)
    sizes=[path.stat().st_size for path in media];total_bytes=sum(sizes);current_bytes=0
    started = time.monotonic();db = sqlite3.connect(database)
    try:
        scan = db.execute("SELECT id FROM scans WHERE completed=1 ORDER BY id DESC LIMIT 1").fetchone()
        if not scan:
            raise ValueError("Index photos before importing favorites")
        library = {}
        for asset_id, digest in db.execute("SELECT id,sha256 FROM assets WHERE scan_id=?", (scan[0],)):
            library.setdefault(digest, []).append(asset_id)
        matched_hashes=set();matched_files=ambiguous_files=unmatched_files=reused=hashed=0
        for index,path in enumerate(media,1):
            stat=path.stat();cached=db.execute("SELECT sha256 FROM favorite_file_cache WHERE source_path=? AND file_size=? AND modified_time=?",(str(path),stat.st_size,stat.st_mtime_ns)).fetchone()
            current_bytes+=stat.st_size
            if cached:digest=cached[0];reused+=1
            else:
                digest=sha256_file(path);hashed+=1
                db.execute("INSERT INTO favorite_file_cache(source_path,file_size,modified_time,sha256) VALUES(?,?,?,?) ON CONFLICT(source_path) DO UPDATE SET file_size=excluded.file_size,modified_time=excluded.modified_time,sha256=excluded.sha256",(str(path),stat.st_size,stat.st_mtime_ns,digest))
            matches=library.get(digest,[])
            if matches:
                matched_files+=1;matched_hashes.add(digest);ambiguous_files+=len(matches)>1
            else:unmatched_files+=1
            if index%25==0:db.commit()
            if progress:progress(stage="favorites",current=index,total=len(media),current_bytes=current_bytes,total_bytes=total_bytes,message="Matching your favorite memories")
        asset_ids=[asset_id for digest in matched_hashes for asset_id in library[digest]]
        db.executemany("INSERT INTO asset_preferences(asset_id,favorite,hidden_from_story) VALUES(?,1,0) ON CONFLICT(asset_id) DO UPDATE SET favorite=1,updated_at=CURRENT_TIMESTAMP",[(asset_id,) for asset_id in asset_ids]);db.commit()
        elapsed=round(time.monotonic()-started,2)
        return {"source":str(source),"favorite_files":len(media),"matched_files":matched_files,"matched_unique_memories":len(matched_hashes),"matched_library_assets":len(asset_ids),"ambiguous_duplicate_files":ambiguous_files,"unmatched_files":unmatched_files,"hashed_files":hashed,"reused_fingerprints":reused,"elapsed_seconds":elapsed,"files_per_second":round(len(media)/elapsed,2) if elapsed else 0,"match_method":"sha256"}
    finally:db.close()
