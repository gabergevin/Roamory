from __future__ import annotations
from datetime import datetime
from .reviews import materialized_events

def event_assets(db,event_id:int,boundary:str|None=None,limit:int=80)->dict:
    event=db.execute("SELECT id,start_time,end_time FROM events WHERE id=?",(event_id,)).fetchone()
    if not event: raise ValueError("event not found")
    split=datetime.fromisoformat(boundary) if boundary else datetime.fromisoformat(event[1])+(datetime.fromisoformat(event[2])-datetime.fromisoformat(event[1]))/2
    rows=db.execute("SELECT a.id,a.filename,a.media_type,a.capture_time_normalized,a.gps_latitude,a.gps_longitude FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.capture_time_normalized IS NOT NULL ORDER BY abs(julianday(a.capture_time_normalized)-julianday(?)),a.capture_time_normalized LIMIT ?",(event_id,split.isoformat(),min(max(limit,4),200))).fetchall()
    assets=sorted([{"id":r[0],"filename":r[1],"media_type":r[2],"capture_time":r[3],"gps_latitude":r[4],"gps_longitude":r[5],"side":"before" if r[3]<=split.isoformat() else "after","thumbnail_url":f"/api/thumbnails/{r[0]}"} for r in rows],key=lambda x:x["capture_time"])
    return {"event_id":event_id,"boundary":split.isoformat(),"before_count":sum(x["side"]=="before" for x in assets),"after_count":sum(x["side"]=="after" for x in assets),"assets":assets}

def _overlap(a,b):
    start=max(datetime.fromisoformat(a["start_time"]),datetime.fromisoformat(b["start_time"]));end=min(datetime.fromisoformat(a["end_time"]),datetime.fromisoformat(b["end_time"]))
    if end<=start:return 0.0
    span=max(datetime.fromisoformat(a["end_time"]),datetime.fromisoformat(b["end_time"]))-min(datetime.fromisoformat(a["start_time"]),datetime.fromisoformat(b["start_time"]))
    return (end-start).total_seconds()/max(span.total_seconds(),1)
def _compact(e):return {f:e.get(f) for f in ("id","parent_event_id","event_type","display_name","start_time","end_time","country","region","city","asset_count")}
def compare_event_runs(db,from_id:int,to_id:int)->dict:
    before,after=materialized_events(db,from_id),materialized_events(db,to_id);remaining={str(e["id"]):e for e in after};changes=[]
    for old in before:
        candidates=[(.7*_overlap(old,new)+.2*(old["event_type"]==new["event_type"])+.1*(old.get("country")==new.get("country")),key,new) for key,new in remaining.items()]
        score,key,new=max(candidates,default=(0,None,None),key=lambda x:x[0])
        if score<.25:changes.append({"status":"removed","from":_compact(old),"to":None,"score":round(score,3)});continue
        del remaining[key];fields=[f for f in ("display_name","start_time","end_time","country","region","city","asset_count") if old.get(f)!=new.get(f)]
        changes.append({"status":"changed" if fields else "unchanged","from":_compact(old),"to":_compact(new),"changed_fields":fields,"score":round(score,3)})
    changes.extend({"status":"added","from":None,"to":_compact(e),"score":0} for e in remaining.values());counts={s:sum(c["status"]==s for c in changes) for s in ("added","removed","changed","unchanged")}
    return {"from_run_id":from_id,"to_run_id":to_id,"counts":counts,"changes":changes}
