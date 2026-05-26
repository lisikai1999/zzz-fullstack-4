"""
Smart Conflict Resolution Engine

Uses graph-theory-based algorithms for multi-party conflict resolution:
1. Interval Graph construction
2. Weighted Interval Scheduling (DP)
3. Gap Analysis for alternative slot generation
4. Multi-party conflict density analysis with scoring
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session

from app.database import Event, Calendar, User, MeetingProposal, MeetingParticipant


@dataclass
class TimeInterval:
    start: datetime
    end: datetime
    user_id: str
    event_id: Optional[str] = None
    title: str = ""
    priority: float = 5.0
    is_flexible: bool = True

    @property
    def duration_minutes(self) -> float:
        return (self.end - self.start).total_seconds() / 60


@dataclass
class ConflictEdge:
    node_a: int
    node_b: int
    overlap_minutes: float


@dataclass
class ConflictGraph:
    nodes: list[TimeInterval] = field(default_factory=list)
    edges: list[ConflictEdge] = field(default_factory=list)
    adjacency: dict[int, set[int]] = field(default_factory=dict)

    def add_node(self, interval: TimeInterval) -> int:
        idx = len(self.nodes)
        self.nodes.append(interval)
        self.adjacency[idx] = set()
        return idx

    def add_edge(self, a: int, b: int, overlap: float):
        self.edges.append(ConflictEdge(a, b, overlap))
        self.adjacency[a].add(b)
        self.adjacency[b].add(a)

    def build_edges(self):
        n = len(self.nodes)
        for i in range(n):
            for j in range(i + 1, n):
                overlap = self._compute_overlap(self.nodes[i], self.nodes[j])
                if overlap > 0:
                    self.add_edge(i, j, overlap)

    def _compute_overlap(self, a: TimeInterval, b: TimeInterval) -> float:
        overlap_start = max(a.start, b.start)
        overlap_end = min(a.end, b.end)
        if overlap_start < overlap_end:
            return (overlap_end - overlap_start).total_seconds() / 60
        return 0


@dataclass
class ProposedResolution:
    proposed_start: datetime
    proposed_end: datetime
    score: float
    participants_available: list[str]
    participants_needing_changes: list[dict]
    displacement_minutes: float
    reason: str


def _get_user_events(user_id: str, start: datetime, end: datetime, db: Session) -> list[Event]:
    cal_ids = [c.id for c in db.query(Calendar).filter(Calendar.owner_id == user_id).all()]
    if not cal_ids:
        return []
    return db.query(Event).filter(
        Event.calendar_id.in_(cal_ids),
        Event.start_time < end.isoformat(),
        Event.end_time > start.isoformat(),
        Event.status != "cancelled",
    ).all()


def _build_conflict_graph(
    participant_ids: list[str],
    search_start: datetime,
    search_end: datetime,
    db: Session,
) -> ConflictGraph:
    graph = ConflictGraph()

    for uid in participant_ids:
        user = db.query(User).filter(User.id == uid).first()
        if not user:
            continue
        events = _get_user_events(uid, search_start, search_end, db)
        for event in events:
            interval = TimeInterval(
                start=datetime.fromisoformat(event.start_time),
                end=datetime.fromisoformat(event.end_time),
                user_id=uid,
                event_id=event.id,
                title=event.title,
                priority=user.priority_weight,
                is_flexible=event.status != "confirmed",
            )
            graph.add_node(interval)

    graph.build_edges()
    return graph


def weighted_interval_scheduling(intervals: list[TimeInterval]) -> list[TimeInterval]:
    """
    DP-based weighted interval scheduling.
    Returns the maximum-weight subset of non-overlapping intervals.
    """
    if not intervals:
        return []

    sorted_intervals = sorted(intervals, key=lambda x: x.end)
    n = len(sorted_intervals)

    def compute_p(i):
        for j in range(i - 1, -1, -1):
            if sorted_intervals[j].end <= sorted_intervals[i].start:
                return j
        return -1

    p = [compute_p(i) for i in range(n)]
    weights = [iv.priority * (10 if not iv.is_flexible else 3) for iv in sorted_intervals]

    dp = [0.0] * (n + 1)
    for i in range(1, n + 1):
        include = weights[i - 1] + (dp[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        exclude = dp[i - 1]
        dp[i] = max(include, exclude)

    selected = []
    i = n
    while i > 0:
        include = weights[i - 1] + (dp[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        if include >= dp[i - 1]:
            selected.append(sorted_intervals[i - 1])
            i = p[i - 1] + 1
        else:
            i -= 1

    return list(reversed(selected))


def _compute_conflict_density(
    participant_ids: list[str],
    search_start: datetime,
    search_end: datetime,
    slot_minutes: int,
    db: Session,
) -> list[tuple[datetime, int]]:
    """Compute how many participants are busy at each time slot."""
    density = []
    current = search_start
    slot_delta = timedelta(minutes=slot_minutes)

    while current < search_end:
        slot_end = current + slot_delta
        busy_count = 0
        for uid in participant_ids:
            events = _get_user_events(uid, current, slot_end, db)
            if events:
                busy_count += 1
        density.append((current, busy_count))
        current = slot_end

    return density


def _find_valleys(
    density: list[tuple[datetime, int]],
    max_density: int,
    min_consecutive: int,
    slot_minutes: int,
) -> list[tuple[datetime, datetime, int]]:
    """Find contiguous periods where conflict density is at or below max_density."""
    valleys = []
    valley_start = None
    valley_max_density = 0

    for i, (time, count) in enumerate(density):
        if count <= max_density:
            if valley_start is None:
                valley_start = time
                valley_max_density = count
            else:
                valley_max_density = max(valley_max_density, count)
        else:
            if valley_start is not None:
                valley_end = time
                slots_count = int((valley_end - valley_start).total_seconds() / 60 / slot_minutes)
                if slots_count >= min_consecutive:
                    valleys.append((valley_start, valley_end, valley_max_density))
            valley_start = None
            valley_max_density = 0

    if valley_start is not None:
        valley_end = density[-1][0] + timedelta(minutes=slot_minutes)
        slots_count = int((valley_end - valley_start).total_seconds() / 60 / slot_minutes)
        if slots_count >= min_consecutive:
            valleys.append((valley_start, valley_end, valley_max_density))

    return valleys


def _score_slot(
    slot_start: datetime,
    slot_end: datetime,
    participant_ids: list[str],
    original_start: Optional[datetime],
    db: Session,
) -> tuple[float, list[str], list[dict], float]:
    """
    Score a candidate time slot.
    Returns (score, available_ids, changes_needed, displacement_minutes)
    """
    available = []
    changes_needed = []
    total_displacement = 0.0

    W_DISPLACEMENT = 0.35
    W_PRIORITY = 0.25
    W_PREFERENCE = 0.20
    W_COVERAGE = 0.20

    total_priority = 0.0
    available_priority = 0.0
    pref_count = 0

    for uid in participant_ids:
        user = db.query(User).filter(User.id == uid).first()
        if not user:
            continue

        total_priority += user.priority_weight
        events = _get_user_events(uid, slot_start, slot_end, db)

        if not events:
            available.append(uid)
            available_priority += user.priority_weight
            pref_start = int(user.preferred_hours_start.split(":")[0])
            pref_end = int(user.preferred_hours_end.split(":")[0])
            if pref_start <= slot_start.hour < pref_end:
                pref_count += 1
        else:
            min_event = min(events, key=lambda e: e.start_time)
            displacement = (slot_end - slot_start).total_seconds() / 60
            total_displacement += displacement
            changes_needed.append({
                "user_id": uid,
                "display_name": user.display_name,
                "conflicting_event": min_event.title,
                "conflicting_event_id": min_event.id,
                "suggested_action": "move",
                "displacement_minutes": displacement,
            })

    n_participants = len(participant_ids)
    if n_participants == 0:
        return 0.0, [], [], 0.0

    displacement_score = 1.0 / (1.0 + total_displacement / 60.0)
    priority_score = available_priority / total_priority if total_priority > 0 else 0
    preference_score = pref_count / n_participants
    coverage_score = len(available) / n_participants

    if original_start and abs((slot_start - original_start).total_seconds()) < 86400:
        displacement_score *= 1.2

    final_score = (
        W_DISPLACEMENT * displacement_score +
        W_PRIORITY * priority_score +
        W_PREFERENCE * preference_score +
        W_COVERAGE * coverage_score
    )

    return final_score, available, changes_needed, total_displacement


def resolve_meeting_conflicts(meeting: MeetingProposal, db: Session) -> dict:
    """
    Main entry point: resolve conflicts for a meeting proposal.
    Uses the full algorithm pipeline:
    1. Build conflict graph
    2. Compute conflict density
    3. Find valleys (low-conflict periods)
    4. Score candidate slots
    5. Return ranked suggestions
    """
    participant_ids = [p.user_id for p in meeting.participants]
    if not participant_ids:
        return {"suggestions": [], "conflict_summary": "No participants"}

    duration = meeting.duration_minutes
    now = datetime.utcnow()
    search_start = now
    search_end = now + timedelta(days=14)

    original_start = None
    if meeting.proposed_slots:
        first_slot = meeting.proposed_slots[0]
        original_start = datetime.fromisoformat(first_slot.start_time)

    graph = _build_conflict_graph(participant_ids, search_start, search_end, db)

    conflict_count = len(graph.edges)
    conflicting_users = set()
    for edge in graph.edges:
        conflicting_users.add(graph.nodes[edge.node_a].user_id)
        conflicting_users.add(graph.nodes[edge.node_b].user_id)

    slot_minutes = 30
    min_consecutive = max(2, duration // slot_minutes)

    density = _compute_conflict_density(
        participant_ids, search_start, search_end, slot_minutes, db
    )

    for max_density_threshold in range(0, len(participant_ids)):
        valleys = _find_valleys(density, max_density_threshold, min_consecutive, slot_minutes)
        if valleys:
            break
    else:
        valleys = []

    suggestions = []
    seen_starts = set()

    for valley_start, valley_end, valley_density in valleys:
        current = valley_start
        while current + timedelta(minutes=duration) <= valley_end:
            slot_end = current + timedelta(minutes=duration)

            if current.hour < 8 or current.hour >= 19:
                current += timedelta(minutes=slot_minutes)
                continue

            start_key = current.isoformat()
            if start_key in seen_starts:
                current += timedelta(minutes=slot_minutes)
                continue
            seen_starts.add(start_key)

            score, available, changes, displacement = _score_slot(
                current, slot_end, participant_ids, original_start, db
            )

            if score > 0.1:
                n_available = len(available)
                n_total = len(participant_ids)
                if n_available == n_total:
                    reason = f"All {n_total} participants are free"
                elif n_available > 0:
                    reason = f"{n_available}/{n_total} participants available, {len(changes)} need rescheduling"
                else:
                    reason = f"All participants have conflicts, but displacement is minimal ({displacement:.0f} min)"

                suggestions.append({
                    "start_time": current.isoformat(),
                    "end_time": slot_end.isoformat(),
                    "score": round(score, 4),
                    "participants_available": available,
                    "participants_needing_changes": changes,
                    "displacement_minutes": displacement,
                    "reason": reason,
                })

            current += timedelta(minutes=slot_minutes)

        if len(suggestions) >= 10:
            break

    suggestions.sort(key=lambda x: x["score"], reverse=True)
    suggestions = suggestions[:5]

    optimal_intervals = weighted_interval_scheduling(graph.nodes)

    return {
        "meeting_id": meeting.id,
        "meeting_title": meeting.title,
        "participant_count": len(participant_ids),
        "total_conflicts_in_graph": conflict_count,
        "conflicting_users": list(conflicting_users),
        "algorithm_used": "interval_graph + weighted_scheduling + density_valley_analysis",
        "suggestions": suggestions,
        "optimal_schedule_size": len(optimal_intervals),
        "conflict_summary": (
            f"Found {conflict_count} pairwise conflicts among {len(conflicting_users)} users. "
            f"Generated {len(suggestions)} optimal alternative slots using graph-based analysis."
        ),
    }
