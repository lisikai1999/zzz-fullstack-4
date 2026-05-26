from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import Team, TeamMember, User, gen_uuid, now_iso
from app.dependencies import get_db, get_current_user

router = APIRouter()


class TeamCreate(BaseModel):
    name: str
    description: Optional[str] = None


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class AddMemberRequest(BaseModel):
    user_id: str
    role: str = "member"


@router.get("")
def list_teams(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    memberships = db.query(TeamMember).filter(TeamMember.user_id == current_user.id).all()
    team_ids = [m.team_id for m in memberships]
    teams = db.query(Team).filter(Team.id.in_(team_ids)).all() if team_ids else []
    return [
        {
            "id": t.id, "name": t.name, "description": t.description,
            "owner_id": t.owner_id, "member_count": len(t.members),
            "my_role": next((m.role for m in memberships if m.team_id == t.id), None),
        }
        for t in teams
    ]


@router.post("")
def create_team(req: TeamCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = Team(id=gen_uuid(), name=req.name, description=req.description, owner_id=current_user.id, created_at=now_iso())
    db.add(team)
    db.flush()
    member = TeamMember(id=gen_uuid(), team_id=team.id, user_id=current_user.id, role="admin", joined_at=now_iso())
    db.add(member)
    db.commit()
    return {"id": team.id, "name": team.name}


@router.get("/{team_id}")
def get_team(team_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    members = [
        {"id": m.id, "user_id": m.user_id, "role": m.role,
         "display_name": m.user.display_name, "avatar_url": m.user.avatar_url}
        for m in team.members
    ]
    return {"id": team.id, "name": team.name, "description": team.description, "owner_id": team.owner_id, "members": members}


@router.put("/{team_id}")
def update_team(team_id: str, req: TeamUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = db.query(Team).filter(Team.id == team_id, Team.owner_id == current_user.id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if req.name is not None:
        team.name = req.name
    if req.description is not None:
        team.description = req.description
    db.commit()
    return {"id": team.id, "name": team.name}


@router.delete("/{team_id}")
def delete_team(team_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = db.query(Team).filter(Team.id == team_id, Team.owner_id == current_user.id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    db.delete(team)
    db.commit()
    return {"ok": True}


@router.post("/{team_id}/members")
def add_member(team_id: str, req: AddMemberRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    existing = db.query(TeamMember).filter(TeamMember.team_id == team_id, TeamMember.user_id == req.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already a member")
    member = TeamMember(id=gen_uuid(), team_id=team_id, user_id=req.user_id, role=req.role, joined_at=now_iso())
    db.add(member)
    db.commit()
    return {"id": member.id}


@router.delete("/{team_id}/members/{user_id}")
def remove_member(team_id: str, user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    member = db.query(TeamMember).filter(TeamMember.team_id == team_id, TeamMember.user_id == user_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    db.delete(member)
    db.commit()
    return {"ok": True}
