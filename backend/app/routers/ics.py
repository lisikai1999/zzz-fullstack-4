from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session
from typing import Optional

from app.database import Event, Calendar, User, gen_uuid, now_iso
from app.dependencies import get_db, get_current_user
from app.services.ics_service import export_calendar_to_ics, import_ics_to_calendar

router = APIRouter()


@router.get("/export/{calendar_id}")
def export_ics(calendar_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found")

    events = db.query(Event).filter(Event.calendar_id == calendar_id).all()
    ics_content = export_calendar_to_ics(cal, events)

    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={"Content-Disposition": f"attachment; filename={cal.name}.ics"},
    )


@router.post("/import/{calendar_id}")
async def import_ics(
    calendar_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cal = db.query(Calendar).filter(Calendar.id == calendar_id, Calendar.owner_id == current_user.id).first()
    if not cal:
        raise HTTPException(status_code=404, detail="Calendar not found or no permission")

    content = await file.read()
    imported_count = import_ics_to_calendar(content.decode("utf-8"), calendar_id, current_user.id, db)
    return {"imported": imported_count}
