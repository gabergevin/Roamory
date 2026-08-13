from __future__ import annotations
import json, re, sqlite3
from pathlib import Path
from .reviews import materialized_events

def safe_name(value): return re.sub(r'[<>:"/\\|?*]+','-',value).strip(' .') or 'Untitled'

def folder_projection(database: Path, run_id: int | None = None):
    db=sqlite3.connect(database); db.row_factory=sqlite3.Row
    try:
        run=db.execute("SELECT id FROM analysis_runs WHERE id=?",(run_id,)).fetchone() if run_id else db.execute("SELECT id FROM analysis_runs ORDER BY id DESC LIMIT 1").fetchone()
        if not run: return {"analysis_run_id":None,"folders":[]}
        rows=materialized_events(db,run[0])
        for row in rows: row["effective_name"] = row["display_name"]
        children={}
        for row in rows: children.setdefault(row['parent_event_id'],[]).append(row)
        folders=[]
        for root in children.get(None,[]):
            root_name=f"{root['start_time'][:10]} to {root['end_time'][:10]} - {safe_name(root['effective_name'])}"; tree={"name":root_name,"event_id":root['id'],"children":[]}
            for child in children.get(root['id'],[]):
                if child['event_type']=='travel_leg': continue
                node={"name":safe_name(child['effective_name']),"event_id":child['id'],"children":[]}
                for leaf in children.get(child['id'],[]):
                    if leaf['event_type']!='travel_leg': node['children'].append({"name":safe_name(leaf['effective_name']),"event_id":leaf['id'],"children":[]})
                tree['children'].append(node)
            folders.append(tree)
        return {"analysis_run_id":run[0],"mode":"virtual_dry_run","filesystem_changes":0,"folders":folders}
    finally: db.close()
