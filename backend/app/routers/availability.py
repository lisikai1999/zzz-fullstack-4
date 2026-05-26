from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import Event, Calendar, User
from app.dependencies import get_db, get_current_user

router = APIRouter()


@router.get("")
def get_availability(
    user_ids: str = Query(..., description="Comma-separated user IDs"),
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uid_list = [uid.strip() for uid in user_ids.split(",")]
    day_start = f"{date}T00:00:00"
    day_end = f"{date}T23:59:59"

    result = {}
    for uid in uid_list:
        user = db.query(User).filter(User.id == uid).first()
        if not user:
            continue

        cal_ids = [c.id for c in db.query(Calendar).filter(Calendar.owner_id == uid).all()]
        events = db.query(Event).filter(
            Event.calendar_id.in_(cal_ids),
            Event.start_time < day_end,
            Event.end_time > day_start,
            Event.status != "cancelled",
        ).order_by(Event.start_time).all()

        busy_slots = [
            {"start": e.start_time, "end": e.end_time, "title": e.title}
            for e in events
        ]

        result[uid] = {
            "display_name": user.display_name,
            "preferred_start": user.preferred_hours_start,
            "preferred_end": user.preferred_hours_end,
            "busy_slots": busy_slots,
        }

    return result


@router.get("/slots")
def find_free_slots(
    user_ids: str = Query(...),
    start: str = Query(...),
    end: str = Query(...),
    duration: int = Query(60, description="Duration in minutes"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uid_list = [uid.strip() for uid in user_ids.split(",")]

    all_busy = []
    for uid in uid_list:
        cal_ids = [c.id for c in db.query(Calendar).filter(Calendar.owner_id == uid).all()]
        events = db.query(Event).filter(
            Event.calendar_id.in_(cal_ids),
            Event.start_time < end,
            Event.end_time > start,
            Event.status != "cancelled",
        ).all()
        for e in events:
            all_busy.append((e.start_time, e.end_time, uid))

    all_busy.sort(key=lambda x: x[0])

    merged = []
    for busy_start, busy_end, _ in all_busy:
        if merged and busy_start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], busy_end))
        else:
            merged.append([busy_start, busy_end])

    free_slots = []
    search_start = start
    duration_td = timedelta(minutes=duration)

    for busy_start, busy_end in merged:
        if busy_start > search_start:
            gap_start = datetime.fromisoformat(search_start)
            gap_end = datetime.fromisoformat(busy_start)
            if (gap_end - gap_start) >= duration_td:
                free_slots.append({"start": search_start, "end": busy_start})
        search_start = max(search_start, busy_end)

    if search_start < end:
        gap_start = datetime.fromisoformat(search_start)
        gap_end = datetime.fromisoformat(end)
        if (gap_end - gap_start) >= duration_td:
            free_slots.append({"start": search_start, "end": end})

    return {"free_slots": free_slots[:10], "total_found": len(free_slots)}
