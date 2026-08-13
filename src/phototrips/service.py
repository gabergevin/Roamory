from datetime import datetime, timezone
from time import monotonic
from pathlib import Path
from .database import InventoryDatabase
from .scanner import MetadataExtractor, build_record, discover_media

def scan_library(source: Path, database_path: Path, extractor: MetadataExtractor | None = None, progress=None) -> dict:
    source = source.resolve()
    if not source.is_dir(): raise ValueError(f"Source is not a directory: {source}")
    started=monotonic();extractor = extractor or MetadataExtractor(); media, unsupported = discover_media(source);sizes={path:path.stat().st_size for path in media};total_bytes=sum(sizes.values())
    report = progress or (lambda **values: None); report(stage="discovered", current=0, total=len(media), current_bytes=0,total_bytes=total_bytes,elapsed_seconds=monotonic()-started,message=f"Found {len(media)} media files")
    db = InventoryDatabase(database_path)
    try:
        reused, changed = [], []
        for index,path in enumerate(media,1):
            stat = path.stat(); modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
            cached = db.reusable(path, stat.st_size, modified, extractor.engine)
            (reused if cached else changed).append(cached or path)
            if index%250==0 or index==len(media): report(stage="checking_cache",current=index,total=len(media),current_bytes=0,total_bytes=total_bytes,elapsed_seconds=monotonic()-started,message="Checking previously indexed files")
        scan_id = db.begin_scan(source, extractor.engine); db.add_assets(scan_id,reused); db.checkpoint(); fresh=[]
        completed_bytes=sum(record.file_size for record in reused);report(stage="indexing",current=len(reused),total=len(media),current_bytes=completed_bytes,total_bytes=total_bytes,elapsed_seconds=monotonic()-started,message=f"Reusing {len(reused)} unchanged files")
        for offset in range(0,len(changed),extractor.batch_size):
            paths=changed[offset:offset+extractor.batch_size]; metadata=extractor.extract_batch(paths)
            for inner in range(0,len(paths),25):
                chunk=[build_record(path,metadata.get(str(path.resolve()),{}),extractor.engine) for path in paths[inner:inner+25]]; fresh.extend(chunk); db.add_assets(scan_id,chunk); db.update_cache(chunk); db.checkpoint()
                completed_bytes+=sum(record.file_size for record in chunk);report(stage="indexing",current=len(reused)+len(fresh),total=len(media),current_bytes=completed_bytes,total_bytes=total_bytes,elapsed_seconds=monotonic()-started,message="Reading metadata and fingerprints")
        db.add_unsupported(scan_id, unsupported); grouping=db.build_asset_groups(scan_id); db.complete(scan_id); result = db.summary(scan_id)
        result.update({"scan_id": scan_id, "source": str(source), "database": str(database_path.resolve()), "extraction_engine": extractor.engine, "reused_asset_count": len(reused), "processed_asset_count": len(fresh),"total_bytes":total_bytes,"elapsed_seconds":round(monotonic()-started,3),**grouping}); result["gps_coverage_percent"] = round(result["gps_count"] * 100 / result["asset_count"], 1) if result["asset_count"] else 0.0; report(stage="complete",current=len(media),total=len(media),current_bytes=total_bytes,total_bytes=total_bytes,elapsed_seconds=result["elapsed_seconds"],message="Index ready",result=result); return result
    finally: db.close()
