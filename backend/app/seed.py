"""
Seed script: populates the database with test data for immediate verification.
Creates 6 users, 2 teams, calendars, 30+ events with deliberate conflicts,
meeting proposals, and notifications.
"""

import uuid
from datetime import datetime, timedelta
from app.database import (
    SessionLocal, init_db, User, Team, TeamMember, Calendar, CalendarShare,
    Event, MeetingProposal, MeetingProposedSlot, MeetingParticipant, Notification,
    gen_uuid, now_iso,
)
from app.services.auth_service import hash_password


def deterministic_id(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, name))


def seed_data():
    init_db()
    db = SessionLocal()

    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    # === USERS ===
    users_data = [
        {"username": "alice", "email": "alice@example.com", "display_name": "Alice Chen",
         "priority_weight": 8, "preferred_hours_start": "08:00", "preferred_hours_end": "16:00"},
        {"username": "bob", "email": "bob@example.com", "display_name": "Bob Kumar",
         "priority_weight": 5, "preferred_hours_start": "09:00", "preferred_hours_end": "17:00"},
        {"username": "carol", "email": "carol@example.com", "display_name": "Carol Smith",
         "priority_weight": 5, "preferred_hours_start": "10:00", "preferred_hours_end": "18:00"},
        {"username": "david", "email": "david@example.com", "display_name": "David Park",
         "priority_weight": 5, "preferred_hours_start": "09:00", "preferred_hours_end": "17:00"},
        {"username": "eve", "email": "eve@example.com", "display_name": "Eve Johnson",
         "priority_weight": 7, "preferred_hours_start": "08:00", "preferred_hours_end": "16:00"},
        {"username": "frank", "email": "frank@example.com", "display_name": "Frank Lee",
         "priority_weight": 4, "preferred_hours_start": "09:00", "preferred_hours_end": "17:00"},
    ]

    users = {}
    pw_hash = hash_password("password123")
    for u in users_data:
        user = User(
            id=deterministic_id(u["username"]),
            username=u["username"],
            email=u["email"],
            display_name=u["display_name"],
            password_hash=pw_hash,
            oauth_provider="local",
            priority_weight=u["priority_weight"],
            preferred_hours_start=u["preferred_hours_start"],
            preferred_hours_end=u["preferred_hours_end"],
            created_at=now_iso(),
            updated_at=now_iso(),
        )
        db.add(user)
        users[u["username"]] = user

    db.flush()

    # === TEAMS ===
    team_frontend = Team(
        id=deterministic_id("frontend-team"),
        name="Frontend Team",
        description="Frontend development team",
        owner_id=users["alice"].id,
        created_at=now_iso(),
    )
    team_alpha = Team(
        id=deterministic_id("project-alpha"),
        name="Project Alpha",
        description="Cross-functional project team",
        owner_id=users["eve"].id,
        created_at=now_iso(),
    )
    db.add_all([team_frontend, team_alpha])
    db.flush()

    # Team members
    frontend_members = [("alice", "admin"), ("bob", "member"), ("carol", "member"), ("david", "member")]
    alpha_members = [("eve", "admin"), ("alice", "member"), ("bob", "member"), ("frank", "member")]

    for username, role in frontend_members:
        db.add(TeamMember(
            id=gen_uuid(), team_id=team_frontend.id,
            user_id=users[username].id, role=role, joined_at=now_iso(),
        ))
    for username, role in alpha_members:
        db.add(TeamMember(
            id=gen_uuid(), team_id=team_alpha.id,
            user_id=users[username].id, role=role, joined_at=now_iso(),
        ))

    db.flush()

    # === CALENDARS ===
    calendars = {}
    colors = {"alice": "#e74c3c", "bob": "#3498db", "carol": "#9b59b6",
              "david": "#2ecc71", "eve": "#f39c12", "frank": "#1abc9c"}

    for username, user in users.items():
        cal = Calendar(
            id=deterministic_id(f"{username}-calendar"),
            name=f"{user.display_name}'s Calendar",
            color=colors[username],
            owner_id=user.id,
            is_default=True,
            visibility="private",
            created_at=now_iso(),
        )
        db.add(cal)
        calendars[username] = cal

    # Shared calendars
    shared_frontend = Calendar(
        id=deterministic_id("frontend-shared-cal"),
        name="Frontend Team Shared",
        color="#e67e22",
        owner_id=users["alice"].id,
        visibility="team",
        created_at=now_iso(),
    )
    shared_alpha = Calendar(
        id=deterministic_id("alpha-shared-cal"),
        name="Project Alpha Milestones",
        color="#8e44ad",
        owner_id=users["eve"].id,
        visibility="team",
        created_at=now_iso(),
    )
    db.add_all([shared_frontend, shared_alpha])
    db.flush()

    # Share calendars with team members
    for username, _ in frontend_members:
        if username != "alice":
            db.add(CalendarShare(
                id=gen_uuid(), calendar_id=shared_frontend.id,
                shared_with_user_id=users[username].id, permission="edit", created_at=now_iso(),
            ))
    for username, _ in alpha_members:
        if username != "eve":
            db.add(CalendarShare(
                id=gen_uuid(), calendar_id=shared_alpha.id,
                shared_with_user_id=users[username].id, permission="view", created_at=now_iso(),
            ))

    db.flush()

    # === EVENTS ===
    def add_event(cal_id, title, day_offset, hour_start, hour_end, user_id, **kwargs):
        start = today + timedelta(days=day_offset, hours=hour_start)
        end = today + timedelta(days=day_offset, hours=hour_end)
        event = Event(
            id=gen_uuid(), calendar_id=cal_id, title=title,
            start_time=start.isoformat(), end_time=end.isoformat(),
            created_by=user_id, created_at=now_iso(), updated_at=now_iso(),
            **kwargs,
        )
        db.add(event)
        return event

    # Alice's events
    for day in range(1, 11):
        add_event(calendars["alice"].id, "Daily Standup", day, 9, 9.5, users["alice"].id)
    add_event(calendars["alice"].id, "Sprint Planning", 2, 14, 15.5, users["alice"].id)
    add_event(calendars["alice"].id, "1:1 with Eve", 3, 10, 10.5, users["alice"].id)
    add_event(calendars["alice"].id, "Code Review Session", 4, 11, 12, users["alice"].id)
    add_event(calendars["alice"].id, "Architecture Meeting", 5, 14, 15.5, users["alice"].id)

    # Bob's events
    add_event(calendars["bob"].id, "Code Review", 1, 11, 12, users["bob"].id)
    add_event(calendars["bob"].id, "Pair Programming", 2, 10, 12, users["bob"].id)
    add_event(calendars["bob"].id, "Team Lunch", 3, 12, 13, users["bob"].id)
    # CONFLICT: Bob has event at T+3 10:00-11:00
    add_event(calendars["bob"].id, "API Integration Work", 3, 10, 11, users["bob"].id)
    add_event(calendars["bob"].id, "Dentist Appointment", 4, 14, 15, users["bob"].id,
              description="Personal appointment")
    add_event(calendars["bob"].id, "Deploy Preparation", 5, 9, 10, users["bob"].id)

    # Carol's events
    add_event(calendars["carol"].id, "Design Review", 1, 13, 14, users["carol"].id)
    add_event(calendars["carol"].id, "Yoga Class", 2, 12, 13, users["carol"].id,
              description="Weekly yoga")
    # CONFLICT: Carol has event at T+3 10:00-11:30
    add_event(calendars["carol"].id, "UX Workshop", 3, 10, 11.5, users["carol"].id)
    add_event(calendars["carol"].id, "Stakeholder Meeting", 3, 15, 16, users["carol"].id)
    add_event(calendars["carol"].id, "Design Sprint", 5, 10, 12, users["carol"].id)

    # David's events
    add_event(calendars["david"].id, "Backend Sync", 2, 10, 11, users["david"].id)
    add_event(calendars["david"].id, "PR Reviews", 3, 14, 15, users["david"].id)
    # CONFLICT: David has deployment at T+5 9:00-11:00
    add_event(calendars["david"].id, "Production Deployment", 5, 9, 11, users["david"].id,
              description="Critical deployment window", status="confirmed")
    add_event(calendars["david"].id, "Monitoring Review", 6, 10, 11, users["david"].id)

    # Eve's events
    add_event(calendars["eve"].id, "Board Prep", 1, 8, 10, users["eve"].id)
    add_event(calendars["eve"].id, "Strategy Meeting", 3, 13, 15, users["eve"].id)
    add_event(calendars["eve"].id, "Budget Review", 4, 9, 10.5, users["eve"].id)
    # CONFLICT: Eve has All-hands at T+5 11:00-12:00 (near David's deployment)
    add_event(calendars["eve"].id, "All-hands Meeting", 5, 11, 12, users["eve"].id)
    add_event(calendars["eve"].id, "Quarterly Planning", 6, 14, 16, users["eve"].id)

    # Frank's events
    add_event(calendars["frank"].id, "Test Automation Review", 2, 14, 15, users["frank"].id)
    # CONFLICT: Frank has bug bash at T+5 10:00-12:00
    add_event(calendars["frank"].id, "Bug Bash", 5, 10, 12, users["frank"].id)
    add_event(calendars["frank"].id, "QA Sync", 4, 10, 11, users["frank"].id)
    add_event(calendars["frank"].id, "Release Testing", 7, 9, 12, users["frank"].id)

    # Shared calendar events
    add_event(shared_frontend.id, "Frontend Weekly", 2, 15, 16, users["alice"].id)
    add_event(shared_alpha.id, "Sprint Demo", 5, 15, 16, users["eve"].id)
    add_event(shared_alpha.id, "Project Kickoff", 1, 14, 15, users["eve"].id)

    db.flush()

    # === MEETING PROPOSALS ===

    # Meeting 1: Sprint Retrospective - has conflicts at T+3
    meeting1 = MeetingProposal(
        id=deterministic_id("meeting-retro"),
        title="Sprint Retrospective",
        description="Discuss what went well and what to improve",
        duration_minutes=60,
        proposed_by=users["eve"].id,
        status="pending",
        location="Conference Room A",
        created_at=now_iso(),
        updated_at=now_iso(),
    )
    db.add(meeting1)
    db.flush()

    # Proposed slots for meeting 1
    slot1_start = today + timedelta(days=3, hours=10)
    slot1_end = today + timedelta(days=3, hours=11)
    slot2_start = today + timedelta(days=3, hours=15)
    slot2_end = today + timedelta(days=3, hours=16)
    slot3_start = today + timedelta(days=4, hours=10)
    slot3_end = today + timedelta(days=4, hours=11)

    db.add_all([
        MeetingProposedSlot(id=gen_uuid(), meeting_id=meeting1.id,
                           start_time=slot1_start.isoformat(), end_time=slot1_end.isoformat()),
        MeetingProposedSlot(id=gen_uuid(), meeting_id=meeting1.id,
                           start_time=slot2_start.isoformat(), end_time=slot2_end.isoformat()),
        MeetingProposedSlot(id=gen_uuid(), meeting_id=meeting1.id,
                           start_time=slot3_start.isoformat(), end_time=slot3_end.isoformat()),
    ])

    for username in ["alice", "bob", "carol", "david"]:
        db.add(MeetingParticipant(
            id=gen_uuid(), meeting_id=meeting1.id,
            user_id=users[username].id, response="pending",
        ))

    # Meeting 2: Design System Review - confirmed
    meeting2 = MeetingProposal(
        id=deterministic_id("meeting-design"),
        title="Design System Review",
        description="Review new component library",
        duration_minutes=60,
        proposed_by=users["alice"].id,
        status="confirmed",
        location="Design Lab",
        selected_slot_start=(today + timedelta(days=2, hours=11)).isoformat(),
        selected_slot_end=(today + timedelta(days=2, hours=12)).isoformat(),
        created_at=now_iso(),
        updated_at=now_iso(),
    )
    db.add(meeting2)
    db.flush()

    db.add(MeetingProposedSlot(
        id=gen_uuid(), meeting_id=meeting2.id,
        start_time=(today + timedelta(days=2, hours=11)).isoformat(),
        end_time=(today + timedelta(days=2, hours=12)).isoformat(),
        score=0.92,
    ))

    for username in ["bob", "carol"]:
        db.add(MeetingParticipant(
            id=gen_uuid(), meeting_id=meeting2.id,
            user_id=users[username].id, response="accepted",
        ))

    # Meeting 3: Release Planning - conflict_detected (T+5 conflicts with David, Eve, Frank)
    meeting3 = MeetingProposal(
        id=deterministic_id("meeting-release"),
        title="Release Planning",
        description="Plan the next release with all stakeholders",
        duration_minutes=60,
        proposed_by=users["eve"].id,
        status="conflict_detected",
        location="Main Conference Room",
        created_at=now_iso(),
        updated_at=now_iso(),
    )
    db.add(meeting3)
    db.flush()

    slot_r1_start = today + timedelta(days=5, hours=10)
    slot_r1_end = today + timedelta(days=5, hours=11)
    slot_r2_start = today + timedelta(days=6, hours=10)
    slot_r2_end = today + timedelta(days=6, hours=11)

    db.add_all([
        MeetingProposedSlot(id=gen_uuid(), meeting_id=meeting3.id,
                           start_time=slot_r1_start.isoformat(), end_time=slot_r1_end.isoformat()),
        MeetingProposedSlot(id=gen_uuid(), meeting_id=meeting3.id,
                           start_time=slot_r2_start.isoformat(), end_time=slot_r2_end.isoformat()),
    ])

    for username in ["alice", "david", "frank"]:
        db.add(MeetingParticipant(
            id=gen_uuid(), meeting_id=meeting3.id,
            user_id=users[username].id, response="pending",
        ))

    db.flush()

    # === NOTIFICATIONS ===
    notifications = [
        (users["alice"].id, "meeting_invite", "Meeting invite: Sprint Retrospective",
         "Eve Johnson invited you to 'Sprint Retrospective'", "meeting", meeting1.id),
        (users["bob"].id, "meeting_invite", "Meeting invite: Sprint Retrospective",
         "Eve Johnson invited you to 'Sprint Retrospective'", "meeting", meeting1.id),
        (users["carol"].id, "meeting_invite", "Meeting invite: Sprint Retrospective",
         "Eve Johnson invited you to 'Sprint Retrospective'", "meeting", meeting1.id),
        (users["david"].id, "meeting_invite", "Meeting invite: Sprint Retrospective",
         "Eve Johnson invited you to 'Sprint Retrospective'", "meeting", meeting1.id),
        (users["bob"].id, "meeting_update", "Meeting confirmed: Design System Review",
         "'Design System Review' confirmed for tomorrow at 11:00", "meeting", meeting2.id),
        (users["carol"].id, "meeting_update", "Meeting confirmed: Design System Review",
         "'Design System Review' confirmed for tomorrow at 11:00", "meeting", meeting2.id),
        (users["alice"].id, "conflict_resolved", "Conflict detected: Release Planning",
         "Schedule conflicts found for 'Release Planning'. View resolution suggestions.", "meeting", meeting3.id),
        (users["david"].id, "conflict_resolved", "Conflict detected: Release Planning",
         "Your 'Production Deployment' conflicts with 'Release Planning'", "meeting", meeting3.id),
        (users["frank"].id, "conflict_resolved", "Conflict detected: Release Planning",
         "Your 'Bug Bash' conflicts with 'Release Planning'", "meeting", meeting3.id),
        (users["bob"].id, "calendar_shared", "Calendar shared with you",
         "Alice Chen shared 'Frontend Team Shared' calendar with you", "calendar", shared_frontend.id),
        (users["carol"].id, "calendar_shared", "Calendar shared with you",
         "Alice Chen shared 'Frontend Team Shared' calendar with you", "calendar", shared_frontend.id),
        (users["alice"].id, "reminder", "Upcoming: Daily Standup",
         "Daily Standup starts in 15 minutes", "event", None),
    ]

    for user_id, type_, title, message, ref_type, ref_id in notifications:
        db.add(Notification(
            id=gen_uuid(), user_id=user_id, type=type_,
            title=title, message=message,
            reference_type=ref_type, reference_id=ref_id,
            created_at=now_iso(),
        ))

    db.commit()
    db.close()
    print("Seed data created successfully!")
    print(f"  - 6 users (login with username/password123)")
    print(f"  - 2 teams")
    print(f"  - 8 calendars")
    print(f"  - 30+ events (with conflicts at T+3 and T+5)")
    print(f"  - 3 meeting proposals")
    print(f"  - 12 notifications")


if __name__ == "__main__":
    seed_data()
