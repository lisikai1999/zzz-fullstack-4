from datetime import datetime
from icalendar import Calendar as ICalendar, Event as IEvent, vDatetime
from sqlalchemy.orm import Session

from app.database import Event, Calendar, gen_uuid, now_iso


def export_calendar_to_ics(calendar: Calendar, events: list[Event]) -> str:
    cal = ICalendar()
    cal.add("prodid", "-//Team Schedule Manager//EN")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", calendar.name)

    for event in events:
        ie = IEvent()
        ie.add("uid", event.id)
        ie.add("summary", event.title)
        if event.description:
            ie.add("description", event.description)
        if event.location:
            ie.add("location", event.location)

        start = datetime.fromisoformat(event.start_time)
        end = datetime.fromisoformat(event.end_time)

        if event.all_day:
            ie.add("dtstart", start.date())
            ie.add("dtend", end.date())
        else:
            ie.add("dtstart", start)
            ie.add("dtend", end)

        if event.recurrence_rule:
            ie.add("rrule", {"FREQ": event.recurrence_rule})

        ie.add("status", event.status.upper())
        cal.add_component(ie)

    return cal.to_ical().decode("utf-8")


def import_ics_to_calendar(ics_content: str, calendar_id: str, user_id: str, db: Session) -> int:
    cal = ICalendar.from_ical(ics_content)
    count = 0

    for component in cal.walk():
        if component.name != "VEVENT":
            continue

        summary = str(component.get("summary", "Imported Event"))
        description = str(component.get("description", "")) if component.get("description") else None
        location = str(component.get("location", "")) if component.get("location") else None

        dtstart = component.get("dtstart")
        dtend = component.get("dtend")

        if not dtstart:
            continue

        start_dt = dtstart.dt
        end_dt = dtend.dt if dtend else start_dt

        all_day = not hasattr(start_dt, "hour")

        if all_day:
            start_str = datetime.combine(start_dt, datetime.min.time()).isoformat()
            end_str = datetime.combine(end_dt, datetime.min.time()).isoformat()
        else:
            start_str = start_dt.isoformat()
            end_str = end_dt.isoformat()

        uid = str(component.get("uid", ""))
        existing = db.query(Event).filter(Event.id == uid, Event.calendar_id == calendar_id).first() if uid else None

        if not existing:
            event = Event(
                id=uid or gen_uuid(),
                calendar_id=calendar_id,
                title=summary,
                description=description,
                location=location,
                start_time=start_str,
                end_time=end_str,
                all_day=all_day,
                created_by=user_id,
                created_at=now_iso(),
                updated_at=now_iso(),
            )
            db.add(event)
            count += 1

    db.commit()
    return count
