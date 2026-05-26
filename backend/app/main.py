from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db, SessionLocal, User
from app.config import FRONTEND_URL
from app.routers import auth, events, calendars, teams, meetings, notifications, availability, ics


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    user_count = db.query(User).count()
    db.close()
    if user_count == 0:
        from app.seed import seed_data
        seed_data()
    yield


app = FastAPI(title="Team Schedule Manager", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(events.router, prefix="/api/events", tags=["events"])
app.include_router(calendars.router, prefix="/api/calendars", tags=["calendars"])
app.include_router(teams.router, prefix="/api/teams", tags=["teams"])
app.include_router(meetings.router, prefix="/api/meetings", tags=["meetings"])
app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
app.include_router(availability.router, prefix="/api/availability", tags=["availability"])
app.include_router(ics.router, prefix="/api/ics", tags=["ics"])


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
