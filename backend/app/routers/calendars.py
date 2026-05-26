from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import Calendar, CalendarShare, User, gen_uuid, now_iso
from app.dependencies import get_db, get_current_user

router = APIRouter()


class CalendarCreate(BaseModel):
    name: str
    description: Optional[str] = None
    color: str = "#3788d8"
    visibility: str = "private"


class CalendarUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    color: Optional[str] = None
    visibility: Optional[str] = None


class ShareRequest(BaseModel):
    shared_with_user_id: Optional[str] = None
    shared_with_team_id: Optional[str] = None
    permission: str = "view"


@router.get("")
def list_calendars(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    owned = db.query(Calendar).filter(Calendar.owner_id == current_user.id).all()
    shared_ids = db.query(CalendarShare.calendar_id).filter(
        CalendarShare.shared_with_user_id == current_user.id
    ).all()
    shared = db.query(Calendar).filter(Calendar.id.in_([s[0] for s in shared_ids])).all() if shared_ids else []

    def to_dict(c):
        return {
            "id": c.id, "name": c.name, "description": c.description,
            "color": c.color, "owner_id": c.owner_id, "is_default": c.is_default,
            "visibility": c.visibility, "is_owned": c.owner_id == current_user.id,
        }

    return [to_dict(c) for c in owned + shared]


@router.post("")
def create_calendar(req: CalendarCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = Calendar(
        id=gen_uuid(), name=req.name, description=req.description,
        color=req.color, owner_id=current_user.id, visibility=req.visibility,
        created_at=now_iso(),
    )
    db.add(cal)
    db.commit()
    return {"id": cal.id, "name": cal.name, "color": cal.color}


@router.get("/{calendar_id}")
def get_calendar(calendar_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")
    return {
        "id": cal.id, "name": cal.name, "description": cal.description,
        "color": cal.color, "owner_id": cal.owner_id, "is_default": cal.is_default,
        "visibility": cal.visibility,
        "shares": [
            {"id": s.id, "shared_with_user_id": s.shared_with_user_id,
             "shared_with_team_id": s.shared_with_team_id, "permission": s.permission}
            for s in cal.shares
        ],
    }


@router.put("/{calendar_id}")
def update_calendar(calendar_id: str, req: CalendarUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id, Calendar.owner_id == current_user.id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")
    if req.name is not None:
        cal.name = req.name
    if req.description is not None:
        cal.description = req.description
    if req.color is not None:
        cal.color = req.color
    if req.visibility is not None:
        cal.visibility = req.visibility
    db.commit()
    return {"id": cal.id, "name": cal.name, "color": cal.color}


@router.delete("/{calendar_id}")
def delete_calendar(calendar_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id, Calendar.owner_id == current_user.id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")
    db.delete(cal)
    db.commit()
    return {"ok": True}


@router.post("/{calendar_id}/share")
def share_calendar(calendar_id: str, req: ShareRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id, Calendar.owner_id == current_user.id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")

    share = CalendarShare(
        id=gen_uuid(), calendar_id=calendar_id,
        shared_with_user_id=req.shared_with_user_id,
        shared_with_team_id=req.shared_with_team_id,
        permission=req.permission, created_at=now_iso(),
    )
    db.add(share)
    db.commit()
    return {"id": share.id}


@router.delete("/{calendar_id}/share/{share_id}")
def revoke_share(calendar_id: str, share_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    share = db.query(CalendarShare).filter(CalendarShare.id == share_id, CalendarShare.calendar_id == calendar_id).first()
    if not share:
        raise HTTPException(status_code=404, detail="Share not found")
    db.delete(share)
    db.commit()
    return {"ok": True}
