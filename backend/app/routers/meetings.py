from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import (
    MeetingProposal, MeetingProposedSlot, MeetingParticipant, User, Notification, gen_uuid, now_iso,
)
from app.dependencies import get_db, get_current_user

router = APIRouter()


class SlotInput(BaseModel):
    start_time: str
    end_time: str


class MeetingCreate(BaseModel):
    title: str
    description: Optional[str] = None
    duration_minutes: int
    location: Optional[str] = None
    participant_ids: list[str]
    proposed_slots: list[SlotInput]


class MeetingRespond(BaseModel):
    response: str  # accepted, declined, tentative


@router.get("")
def list_meetings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    as_proposer = db.query(MeetingProposal).filter(MeetingProposal.proposed_by == current_user.id).all()
    as_participant_ids = [mp.meeting_id for mp in db.query(MeetingParticipant).filter(
        MeetingParticipant.user_id == current_user.id).all()]
    as_participant = db.query(MeetingProposal).filter(
        MeetingProposal.id.in_(as_participant_ids)
    ).all() if as_participant_ids else []

    all_meetings = {m.id: m for m in as_proposer + as_participant}
    result = []
    for m in all_meetings.values():
        participants = [
            {"user_id": p.user_id, "response": p.response, "is_required": p.is_required,
             "display_name": p.user.display_name}
            for p in m.participants
        ]
        slots = [
            {"id": s.id, "start_time": s.start_time, "end_time": s.end_time,
             "score": s.score, "is_auto_suggested": s.is_auto_suggested}
            for s in m.proposed_slots
        ]
        result.append({
            "id": m.id, "title": m.title, "description": m.description,
            "duration_minutes": m.duration_minutes, "proposed_by": m.proposed_by,
            "status": m.status, "location": m.location,
            "selected_slot_start": m.selected_slot_start,
            "selected_slot_end": m.selected_slot_end,
            "participants": participants, "proposed_slots": slots,
            "created_at": m.created_at,
        })
    return result


@router.post("")
def create_meeting(req: MeetingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    meeting = MeetingProposal(
        id=gen_uuid(), title=req.title, description=req.description,
        duration_minutes=req.duration_minutes, proposed_by=current_user.id,
        location=req.location, created_at=now_iso(), updated_at=now_iso(),
    )
    db.add(meeting)
    db.flush()

    for slot in req.proposed_slots:
        db.add(MeetingProposedSlot(
            id=gen_uuid(), meeting_id=meeting.id,
            start_time=slot.start_time, end_time=slot.end_time,
        ))

    for uid in req.participant_ids:
        db.add(MeetingParticipant(
            id=gen_uuid(), meeting_id=meeting.id, user_id=uid,
        ))
        db.add(Notification(
            id=gen_uuid(), user_id=uid, type="meeting_invite",
            title=f"Meeting invite: {req.title}",
            message=f"{current_user.display_name} invited you to '{req.title}'",
            reference_type="meeting", reference_id=meeting.id, created_at=now_iso(),
        ))

    db.commit()
    return {"id": meeting.id, "title": meeting.title, "status": meeting.status}


@router.get("/{meeting_id}")
def get_meeting(meeting_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = db.query(MeetingProposal).filter(MeetingProposal.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found")
    participants = [
        {"user_id": p.user_id, "response": p.response, "is_required": p.is_required,
         "display_name": p.user.display_name}
        for p in m.participants
    ]
    slots = [
        {"id": s.id, "start_time": s.start_time, "end_time": s.end_time,
         "score": s.score, "is_auto_suggested": s.is_auto_suggested}
        for s in m.proposed_slots
    ]
    return {
        "id": m.id, "title": m.title, "description": m.description,
        "duration_minutes": m.duration_minutes, "proposed_by": m.proposed_by,
        "status": m.status, "location": m.location,
        "selected_slot_start": m.selected_slot_start,
        "selected_slot_end": m.selected_slot_end,
        "participants": participants, "proposed_slots": slots,
        "proposer_name": m.proposer.display_name,
    }


@router.post("/{meeting_id}/respond")
def respond_meeting(meeting_id: str, req: MeetingRespond, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    participant = db.query(MeetingParticipant).filter(
        MeetingParticipant.meeting_id == meeting_id,
        MeetingParticipant.user_id == current_user.id,
    ).first()
    if not participant:
        raise HTTPException(status_code=404, detail="Not a participant")
    participant.response = req.response
    participant.responded_at = now_iso()
    db.commit()
    return {"ok": True, "response": req.response}


@router.post("/{meeting_id}/confirm")
def confirm_meeting(meeting_id: str, slot_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    meeting = db.query(MeetingProposal).filter(
        MeetingProposal.id == meeting_id, MeetingProposal.proposed_by == current_user.id
    ).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    slot = db.query(MeetingProposedSlot).filter(MeetingProposedSlot.id == slot_id).first()
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")

    meeting.status = "confirmed"
    meeting.selected_slot_start = slot.start_time
    meeting.selected_slot_end = slot.end_time
    meeting.updated_at = now_iso()

    for p in meeting.participants:
        db.add(Notification(
            id=gen_uuid(), user_id=p.user_id, type="meeting_update",
            title=f"Meeting confirmed: {meeting.title}",
            message=f"'{meeting.title}' confirmed for {slot.start_time}",
            reference_type="meeting", reference_id=meeting.id, created_at=now_iso(),
        ))

    db.commit()
    return {"ok": True, "selected_start": slot.start_time, "selected_end": slot.end_time}


@router.get("/{meeting_id}/resolve-conflicts")
def resolve_conflicts(meeting_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.services.conflict_resolver import resolve_meeting_conflicts
    meeting = db.query(MeetingProposal).filter(MeetingProposal.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    result = resolve_meeting_conflicts(meeting, db)

    for suggestion in result.get("suggestions", []):
        existing = db.query(MeetingProposedSlot).filter(
            MeetingProposedSlot.meeting_id == meeting_id,
            MeetingProposedSlot.start_time == suggestion["start_time"],
        ).first()
        if not existing:
            db.add(MeetingProposedSlot(
                id=gen_uuid(), meeting_id=meeting_id,
                start_time=suggestion["start_time"], end_time=suggestion["end_time"],
                score=suggestion["score"], is_auto_suggested=True,
            ))

    if meeting.status == "pending":
        meeting.status = "conflict_detected"
        meeting.updated_at = now_iso()
    db.commit()

    return result


@router.delete("/{meeting_id}")
def cancel_meeting(meeting_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    meeting = db.query(MeetingProposal).filter(
        MeetingProposal.id == meeting_id, MeetingProposal.proposed_by == current_user.id
    ).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    meeting.status = "cancelled"
    meeting.updated_at = now_iso()
    db.commit()
    return {"ok": True}
