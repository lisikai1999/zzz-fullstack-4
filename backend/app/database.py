import uuid
from datetime import datetime
from sqlalchemy import create_engine, Column, String, Boolean, Integer, Float, Text, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import sessionmaker, DeclarativeBase, relationship

from app.config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def gen_uuid():
    return str(uuid.uuid4())


def now_iso():
    return datetime.utcnow().isoformat()


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    display_name = Column(String, nullable=False)
    avatar_url = Column(String)
    oauth_provider = Column(String)
    oauth_id = Column(String)
    password_hash = Column(String)
    timezone = Column(String, default="UTC")
    priority_weight = Column(Integer, default=5)
    preferred_hours_start = Column(String, default="09:00")
    preferred_hours_end = Column(String, default="17:00")
    created_at = Column(String, default=now_iso)
    updated_at = Column(String, default=now_iso)

    calendars = relationship("Calendar", back_populates="owner")
    team_memberships = relationship("TeamMember", back_populates="user")
    notifications = relationship("Notification", back_populates="user")


class Team(Base):
    __tablename__ = "teams"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    description = Column(Text)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(String, default=now_iso)

    owner = relationship("User")
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(String, primary_key=True, default=gen_uuid)
    team_id = Column(String, ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, default="member")
    joined_at = Column(String, default=now_iso)

    team = relationship("Team", back_populates="members")
    user = relationship("User", back_populates="team_memberships")

    __table_args__ = (UniqueConstraint("team_id", "user_id"),)


class Calendar(Base):
    __tablename__ = "calendars"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    description = Column(Text)
    color = Column(String, default="#3788d8")
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    is_default = Column(Boolean, default=False)
    visibility = Column(String, default="private")
    created_at = Column(String, default=now_iso)

    owner = relationship("User", back_populates="calendars")
    events = relationship("Event", back_populates="calendar", cascade="all, delete-orphan")
    shares = relationship("CalendarShare", back_populates="calendar", cascade="all, delete-orphan")


class CalendarShare(Base):
    __tablename__ = "calendar_shares"

    id = Column(String, primary_key=True, default=gen_uuid)
    calendar_id = Column(String, ForeignKey("calendars.id", ondelete="CASCADE"), nullable=False)
    shared_with_user_id = Column(String, ForeignKey("users.id"))
    shared_with_team_id = Column(String, ForeignKey("teams.id"))
    permission = Column(String, default="view")
    created_at = Column(String, default=now_iso)

    calendar = relationship("Calendar", back_populates="shares")


class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=gen_uuid)
    calendar_id = Column(String, ForeignKey("calendars.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    location = Column(String)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=False)
    all_day = Column(Boolean, default=False)
    recurrence_rule = Column(String)
    color = Column(String)
    status = Column(String, default="confirmed")
    created_by = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(String, default=now_iso)
    updated_at = Column(String, default=now_iso)

    calendar = relationship("Calendar", back_populates="events")
    creator = relationship("User")

    __table_args__ = (
        Index("idx_events_calendar", "calendar_id"),
        Index("idx_events_time", "start_time", "end_time"),
    )


class MeetingProposal(Base):
    __tablename__ = "meeting_proposals"

    id = Column(String, primary_key=True, default=gen_uuid)
    title = Column(String, nullable=False)
    description = Column(Text)
    duration_minutes = Column(Integer, nullable=False)
    proposed_by = Column(String, ForeignKey("users.id"), nullable=False)
    status = Column(String, default="pending")
    selected_slot_start = Column(String)
    selected_slot_end = Column(String)
    location = Column(String)
    created_at = Column(String, default=now_iso)
    updated_at = Column(String, default=now_iso)

    proposer = relationship("User")
    participants = relationship("MeetingParticipant", back_populates="meeting", cascade="all, delete-orphan")
    proposed_slots = relationship("MeetingProposedSlot", back_populates="meeting", cascade="all, delete-orphan")


class MeetingProposedSlot(Base):
    __tablename__ = "meeting_proposed_slots"

    id = Column(String, primary_key=True, default=gen_uuid)
    meeting_id = Column(String, ForeignKey("meeting_proposals.id", ondelete="CASCADE"), nullable=False)
    start_time = Column(String, nullable=False)
    end_time = Column(String, nullable=False)
    score = Column(Float, default=0.0)
    is_auto_suggested = Column(Boolean, default=False)

    meeting = relationship("MeetingProposal", back_populates="proposed_slots")


class MeetingParticipant(Base):
    __tablename__ = "meeting_participants"

    id = Column(String, primary_key=True, default=gen_uuid)
    meeting_id = Column(String, ForeignKey("meeting_proposals.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    response = Column(String, default="pending")
    is_required = Column(Boolean, default=True)
    responded_at = Column(String)

    meeting = relationship("MeetingProposal", back_populates="participants")
    user = relationship("User")

    __table_args__ = (UniqueConstraint("meeting_id", "user_id"),)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    message = Column(Text)
    reference_type = Column(String)
    reference_id = Column(String)
    is_read = Column(Boolean, default=False)
    created_at = Column(String, default=now_iso)

    user = relationship("User", back_populates="notifications")

    __table_args__ = (
        Index("idx_notifications_user", "user_id", "is_read"),
    )


def init_db():
    Base.metadata.create_all(bind=engine)
