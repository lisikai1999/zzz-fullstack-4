from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import Event, Calendar, CalendarShare, User, gen_uuid, now_iso
from app.dependencies import get_db, get_current_user

router = APIRouter()


class EventCreate(BaseModel):
    calendar_id: str
    title: str
    description: Optional[str] = None
    location: Optional[str] = None
    start_time: str
    end_time: str
    all_day: bool = False
    recurrence_rule: Optional[str] = None
    color: Optional[str] = None
    status: str = "confirmed"


class EventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    all_day: Optional[bool] = None
    color: Optional[str] = None
    status: Optional[str] = None


def event_to_dict(e: Event) -> dict:
    return {
        "id": e.id, "calendar_id": e.calendar_id, "title": e.title,
        "description": e.description, "location": e.location,
        "start_time": e.start_time, "end_time": e.end_time,
        "all_day": e.all_day, "recurrence_rule": e.recurrence_rule,
        "color": e.color or (e.calendar.color if e.calendar else None),
        "status": e.status, "created_by": e.created_by,
    }


@router.get("")
def list_events(
    start: Optional[str] = None,
    end: Optional[str] = None,
    calendar_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    owned_cal_ids = [c.id for c in db.query(Calendar).filter(Calendar.owner_id == current_user.id).all()]
    shared_cal_ids = [s[0] for s in db.query(CalendarShare.calendar_id).filter(
        CalendarShare.shared_with_user_id == current_user.id
    ).all()]
    accessible_ids = owned_cal_ids + shared_cal_ids

    query = db.query(Event).filter(Event.calendar_id.in_(accessible_ids))

    if calendar_id:
        query = query.filter(Event.calendar_id == calendar_id)
    if start:
        query = query.filter(Event.end_time >= start)
    if end:
        query = query.filter(Event.start_time <= end)

    events = query.order_by(Event.start_time).all()
    return [event_to_dict(e) for e in events]


@router.post("")
def create_event(req: EventCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == req.calendar_id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")
    if cal.owner_id != current_user.id:
        share = db.query(CalendarShare).filter(
            CalendarShare.calendar_id == req.calendar_id,
            CalendarShare.shared_with_user_id == current_user.id,
            CalendarShare.permission.in_(["edit", "admin"]),
        ).first()
        if not share:
            raise HTTPException(status_code=403, detail="No edit permission")

    event = Event(
        id=gen_uuid(), calendar_id=req.calendar_id, title=req.title,
        description=req.description, location=req.location,
        start_time=req.start_time, end_time=req.end_time,
        all_day=req.all_day, recurrence_rule=req.recurrence_rule,
        color=req.color, status=req.status, created_by=current_user.id,
        created_at=now_iso(), updated_at=now_iso(),
    )
    db.add(event)
    db.commit()
    return event_to_dict(event)


@router.get("/conflicts")
def check_conflicts(
    start: str,
    end: str,
    user_ids: str = Query(..., description="Comma-separated user IDs"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uid_list = [uid.strip() for uid in user_ids.split(",")]
    conflicts = {}
    for uid in uid_list:
        user_cals = db.query(Calendar.id).filter(Calendar.owner_id == uid).all()
        cal_ids = [c[0] for c in user_cals]
        overlapping = db.query(Event).filter(
            Event.calendar_id.in_(cal_ids),
            Event.start_time < end,
            Event.end_time > start,
            Event.status != "cancelled",
        ).all()
        if overlapping:
            conflicts[uid] = [event_to_dict(e) for e in overlapping]
    return {"conflicts": conflicts, "has_conflicts": len(conflicts) > 0}


@router.get("/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event_to_dict(event)


@router.put("/{event_id}")
def update_event(event_id: str, req: EventUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    if req.title is not None:
        event.title = req.title
    if req.description is not None:
        event.description = req.description
    if req.location is not None:
        event.location = req.location
    if req.start_time is not None:
        event.start_time = req.start_time
    if req.end_time is not None:
        event.end_time = req.end_time
    if req.all_day is not None:
        event.all_day = req.all_day
    if req.color is not None:
        event.color = req.color
    if req.status is not None:
        event.status = req.status
    event.updated_at = now_iso()
    db.commit()
    return event_to_dict(event)


@router.delete("/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(event)
    db.commit()
    return {"ok": True}
