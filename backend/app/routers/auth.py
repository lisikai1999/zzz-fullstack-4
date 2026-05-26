from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
import httpx

from app.database import User, gen_uuid, now_iso
from app.dependencies import get_db, get_current_user
from app.services.auth_service import hash_password, verify_password, create_access_token
from app.config import GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, GITHUB_REDIRECT_URI, FRONTEND_URL

router = APIRouter()


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    display_name: str | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    display_name: str


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    display_name: str
    avatar_url: str | None
    timezone: str
    priority_weight: int
    preferred_hours_start: str
    preferred_hours_end: str


@router.post("/register", response_model=TokenResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter((User.username == req.username) | (User.email == req.email)).first():
        raise HTTPException(status_code=400, detail="Username or email already exists")

    user = User(
        id=gen_uuid(),
        username=req.username,
        email=req.email,
        display_name=req.display_name or req.username,
        password_hash=hash_password(req.password),
        oauth_provider="local",
        created_at=now_iso(),
        updated_at=now_iso(),
    )
    db.add(user)
    db.commit()

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username).first()
    if not user or not user.password_hash or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user.id)
    return TokenResponse(access_token=token, user_id=user.id, display_name=user.display_name)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        display_name=current_user.display_name,
        avatar_url=current_user.avatar_url,
        timezone=current_user.timezone,
        priority_weight=current_user.priority_weight,
        preferred_hours_start=current_user.preferred_hours_start,
        preferred_hours_end=current_user.preferred_hours_end,
    )


@router.get("/github")
def github_login():
    url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}&redirect_uri={GITHUB_REDIRECT_URI}&scope=user:email"
    )
    return RedirectResponse(url=url)


@router.get("/github/callback")
async def github_callback(code: str, db: Session = Depends(get_db)):
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            json={"client_id": GITHUB_CLIENT_ID, "client_secret": GITHUB_CLIENT_SECRET, "code": code},
            headers={"Accept": "application/json"},
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="GitHub OAuth failed")

        user_resp = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        gh_user = user_resp.json()

    github_id = str(gh_user["id"])
    user = db.query(User).filter(User.oauth_provider == "github", User.oauth_id == github_id).first()

    if not user:
        user = User(
            id=gen_uuid(),
            username=gh_user.get("login", f"github_{github_id}"),
            email=gh_user.get("email") or f"{github_id}@github.local",
            display_name=gh_user.get("name") or gh_user.get("login"),
            avatar_url=gh_user.get("avatar_url"),
            oauth_provider="github",
            oauth_id=github_id,
            created_at=now_iso(),
            updated_at=now_iso(),
        )
        db.add(user)
        db.commit()

    jwt_token = create_access_token(user.id)
    return RedirectResponse(url=f"{FRONTEND_URL}/oauth/callback?token={jwt_token}")


@router.get("/users/search")
def search_users(q: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    users = db.query(User).filter(
        (User.username.contains(q)) | (User.display_name.contains(q)) | (User.email.contains(q))
    ).limit(20).all()
    return [
        {"id": u.id, "username": u.username, "display_name": u.display_name, "avatar_url": u.avatar_url}
        for u in users
    ]
