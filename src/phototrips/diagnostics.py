import json, sqlite3, statistics
from datetime import datetime
from pathlib import Path

def analyze_clock_offsets(database: Path):
    db=sqlite3.connect(database)
    try:
        run=db.execute("SELECT id,scan_id FROM analysis_runs ORDER BY id DESC LIMIT 1").fetchone()
        if not run: raise ValueError("Run analysis first")
        run_id,scan_id=run; rows=db.execute("SELECT id,capture_time_normalized,gps_latitude,camera_make,camera_model FROM assets WHERE scan_id=? AND capture_time_normalized IS NOT NULL",(scan_id,)).fetchall(); anchors=[datetime.fromisoformat(r[1]).replace(tzinfo=None) for r in rows if r[2] is not None]; devices={}
        for _,captured,gps,make,model in rows:
            if gps is not None or not(make or model) or not anchors: continue
            delta=min(abs((a-datetime.fromisoformat(captured).replace(tzinfo=None)).total_seconds())/60 for a in anchors); devices.setdefault(f"{make or ''} {model or ''}".strip(),[]).append(delta)
        output=[]
        for device,values in devices.items():
            median=statistics.median(values); status="suspicious_offset" if len(values)>=5 and median>=30 else "no_consistent_offset_detected"; evidence=[f"{len(values)} GPS-less timestamp(s) compared to nearest GPS anchors",f"median nearest-anchor distance {median:.1f} minutes","diagnostic only; no timestamp correction applied"]
            db.execute("INSERT OR REPLACE INTO clock_diagnostics VALUES(?,?,?,?,?,?)",(run_id,device,len(values),median,status,json.dumps(evidence))); output.append({"device":device,"samples":len(values),"median_offset_minutes":round(median,1),"status":status,"evidence":evidence})
        db.commit(); return {"analysis_run_id":run_id,"devices":output}
    finally: db.close()
