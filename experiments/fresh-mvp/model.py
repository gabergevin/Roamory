"""Read-only synthetic fixture adapter to the existing Roamory clustering core.
No scan, no file writes, no media; the only generated output is HTML on explicit CLI invocation.
"""
from pathlib import Path
import json, sys
from datetime import datetime, timezone
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"src"))
from phototrips.clustering import LocatedAsset, KnownPlace, ClusteringConfig, propose_trips, haversine_km

def analyse(fixture):
    home=fixture["home"]
    config=ClusteringConfig(KnownPlace(home["name"],home["lat"],home["lon"],30,"home"), preferred_regions=())
    rows={row["id"]:dict(row) for row in fixture["items"]}
    unique=[]; duplicate=[]; seen={}
    unresolved=[]; located=[]; no_gps=[]
    for r in rows.values():
        if r["hash"] in seen:
            duplicate.append({"id":r["id"],"of":seen[r["hash"]]})
            continue
        seen[r["hash"]]=r["id"];unique.append(r)
        try: date=datetime.fromisoformat(r["date"])
        except (TypeError,ValueError):
            unresolved.append({"id":r["id"],"reason":"Date inconnue"});continue
        if date.tzinfo is None:
            unresolved.append({"id":r["id"],"reason":"Fuseau horaire inconnu"});continue
        date=date.astimezone(timezone.utc)
        if r["lat"] is None or r["lon"] is None:
            no_gps.append((r,date));continue
        located.append(LocatedAsset(r["id"],date,r["lat"],r["lon"],r.get("country"),None,r.get("city")))
    events=propose_trips(located,config)
    maps={a.asset_id:a for a in located}
    groups=[]; belongs={}
    for j,event in enumerate(events,1):
        ids=list(event.asset_ids)
        gid=f"trip-{j}"
        for i in ids: belongs[i]=gid
        anchors=[maps[i] for i in ids]
        chapters=[]
        for a in anchors:
            label=a.city or a.country or "Lieu GPS"
            if not chapters or chapters[-1]["name"]!=label:
                chapters.append({"name":label,"lat":a.latitude,"lon":a.longitude,"count":0})
            chapters[-1]["count"]+=1
        groups.append({"id":gid,"name":event.proposed_name,"start":min(rows[i]["date"][:10] for i in ids),"end":max(rows[i]["date"][:10] for i in ids),"ids":ids,"chapters":chapters,"suggestions":[],"evidence":"Regroupement par dates, positions GPS et repère de départ. À confirmer."})
    anchors=sorted(located,key=lambda a:a.captured_at)
    for r,t in no_gps:
        before=next((a for a in reversed(anchors) if a.captured_at<t),None)
        after=next((a for a in anchors if a.captured_at>t),None)
        if before and after and belongs.get(before.asset_id) and belongs.get(before.asset_id)==belongs.get(after.asset_id) and (after.captured_at-before.captured_at).total_seconds()<=21600 and haversine_km(before.latitude,before.longitude,after.latitude,after.longitude)<=50:
            group=next(g for g in groups if g["id"]==belongs[before.asset_id])
            group["suggestions"].append({"id":r["id"],"reason":"Entre deux photos du même voyage, à moins de 6 h et 50 km; position non inventée."})
        else: unresolved.append({"id":r["id"],"reason":"GPS absent; aucun rapprochement assez solide"})
    home_ids=[a.asset_id for a in located if a.asset_id not in belongs]
    return {"groups":groups,"duplicates":duplicate,"unresolved":unresolved,"home_ids":home_ids,"items":list(rows.values()),"total":len(rows),"unique":len(unique)}

def build():
    here=Path(__file__).resolve().parent
    fixture=json.loads((here/"fixture.json").read_text(encoding="utf-8-sig"))
    model=analyse(fixture)
    html=(here/"template.html").read_text(encoding="utf-8")
    data=json.dumps(model,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    prior=(here/"index.html").read_text(encoding="utf-8")
    start=prior.index("<svg",prior.index('id="map"')); end=prior.index("</svg>",start)+6
    (here/"index.html").write_text(html.replace("/*MODEL*/null",data).replace("/*MAP*/",prior[start:end]),encoding="utf-8")
    print(f"{len(model['groups'])} groups, {len(model['duplicates'])} duplicate, {len(model['unresolved'])} uncertain")

if __name__=="__main__":build()
