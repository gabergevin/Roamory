from __future__ import annotations

import json
from datetime import datetime


ALLOWED_OPERATIONS = {"rename", "exclude", "location", "merge", "split"}


def _event(db, event_id: int):
    return db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()


def add_operation(db, run_id: int, operation_type: str, payload: dict) -> int:
    if operation_type not in ALLOWED_OPERATIONS:
        raise ValueError("unsupported operation")
    ids = payload.get("event_ids") or [payload.get("event_id")]
    if not ids or any(not isinstance(value, int) for value in ids):
        raise ValueError("event id is required")
    rows = [_event(db, value) for value in ids]
    if any(row is None or row[1] != run_id for row in rows):
        raise ValueError("event does not belong to analysis run")
    if operation_type == "merge":
        if len(set(ids)) < 2 or len({(row[2], row[3]) for row in rows}) != 1:
            raise ValueError("merge requires sibling events of the same type")
    if operation_type == "split":
        row = rows[0]
        if db.execute("SELECT 1 FROM events WHERE parent_event_id=? LIMIT 1", (row[0],)).fetchone():
            raise ValueError("only leaf events can be split")
        split_time = datetime.fromisoformat(payload.get("split_time", ""))
        if not datetime.fromisoformat(row[5]) < split_time < datetime.fromisoformat(row[6]):
            raise ValueError("split time must fall inside the event")
    cursor = db.execute(
        "INSERT INTO review_operations(analysis_run_id,operation_type,payload_json) VALUES(?,?,?)",
        (run_id, operation_type, json.dumps(payload, ensure_ascii=False)),
    )
    db.commit()
    return int(cursor.lastrowid)


def undo_operation(db, operation_id: int) -> bool:
    cursor = db.execute(
        "UPDATE review_operations SET undone_at=CURRENT_TIMESTAMP WHERE id=? AND undone_at IS NULL",
        (operation_id,),
    )
    db.commit()
    return cursor.rowcount == 1


def operation_history(db, run_id: int) -> list[dict]:
    return [
        {"id": row[0], "operation_type": row[1], "payload": json.loads(row[2]), "created_at": row[3], "undone_at": row[4]}
        for row in db.execute(
            "SELECT id,operation_type,payload_json,created_at,undone_at FROM review_operations WHERE analysis_run_id=? ORDER BY id DESC",
            (run_id,),
        )
    ]


def materialized_events(db, run_id: int) -> list[dict]:
    db.row_factory = __import__("sqlite3").Row
    rows = [dict(row) for row in db.execute(
        "SELECT e.*,coalesce(c.confirmed_name,e.proposed_name) display_name,coalesce(c.excluded,0) excluded,"
        "(SELECT count(*) FROM event_assets ea WHERE ea.event_id=e.id) asset_count "
        "FROM events e LEFT JOIN event_corrections c ON c.event_id=e.id WHERE e.analysis_run_id=? ORDER BY e.start_time,e.id",
        (run_id,),
    )]
    events = {row["id"]: row for row in rows}
    operations = list(db.execute(
        "SELECT id,operation_type,payload_json FROM review_operations WHERE analysis_run_id=? AND undone_at IS NULL ORDER BY id",
        (run_id,),
    ))
    synthetic = []
    for operation_id, operation_type, raw_payload in operations:
        payload = json.loads(raw_payload)
        if operation_type in {"rename", "exclude", "location"}:
            event = events.get(payload["event_id"])
            if not event:
                continue
            if operation_type == "rename": event["display_name"] = payload["name"].strip() or event["proposed_name"]
            elif operation_type == "exclude": event["excluded"] = 1 if payload.get("excluded", True) else 0
            else:
                for field in ("country", "region", "city"):
                    if field in payload: event[field] = payload[field] or None
                if payload.get("name"): event["display_name"] = payload["name"]
        elif operation_type == "merge":
            members = [events[value] for value in payload["event_ids"] if value in events]
            if len(members) < 2: continue
            target = min(members, key=lambda event: (event["start_time"], event["id"]))
            target["start_time"] = min(event["start_time"] for event in members)
            target["end_time"] = max(event["end_time"] for event in members)
            target["asset_count"] = sum(event["asset_count"] for event in members)
            target["display_name"] = payload.get("name") or target["display_name"]
            target["merged_event_ids"] = [event["id"] for event in members]
            for event in members:
                if event is not target: event["excluded"] = 1
        elif operation_type == "split":
            base = events.get(payload["event_id"])
            if not base or base.get("excluded"): continue
            boundary = payload["split_time"]
            counts = [db.execute(
                "SELECT count(*) FROM event_assets ea JOIN assets a ON a.id=ea.asset_id WHERE ea.event_id=? AND a.capture_time_normalized " + comparator + " ?",
                (base["id"], boundary),
            ).fetchone()[0] for comparator in ("<=", ">")]
            left, right = dict(base), dict(base)
            left.update(id=f"split-{operation_id}-1", end_time=boundary, display_name=payload.get("first_name") or f'{base["display_name"]} — Part 1', asset_count=counts[0], synthetic=True)
            right.update(id=f"split-{operation_id}-2", start_time=boundary, display_name=payload.get("second_name") or f'{base["display_name"]} — Part 2', asset_count=counts[1], synthetic=True)
            base["excluded"] = 1
            synthetic.extend((left, right))
    return sorted([event for event in events.values() if not event.get("excluded")] + synthetic, key=lambda event: (event["start_time"], str(event["id"])))
