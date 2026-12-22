"""3.4 Login and user roles: register, login, logout, and permission checks."""
import hashlib
import os
import secrets
from datetime import timedelta
from typing import Annotated, Optional

import bcrypt
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LoginSession, User, utc_now

COOKIE_NAME = "gpmaps_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true").lower() == "true"
SESSION_LIFETIME = timedelta(days=7)
MAX_PASSWORD_BYTES = 72  # bcrypt limit

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
Db = Annotated[Session, Depends(get_db)]


# ---------- Request and response shapes ----------
class RegisterIn(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > MAX_PASSWORD_BYTES:
            raise ValueError("Password must be at most 72 bytes")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    """What the API returns. The password hash is never included."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    role: str


# ---------- Passwords and tokens ----------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def password_matches(password: str, password_hash: str) -> bool:
    raw = password.encode()
    if len(raw) > MAX_PASSWORD_BYTES:
        return False
    return bcrypt.checkpw(raw, password_hash.encode())


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


# Checked when the email is unknown, so both failures take a similar time.
DUMMY_HASH = hash_password("not-a-real-password")


# ---------- Permission checks, reused by other endpoints ----------
def get_current_user(
    db: Db, token: Annotated[Optional[str], Cookie(alias=COOKIE_NAME)] = None
) -> User:
    """Allow only logged-in users; otherwise 401."""
    if token:
        session = db.scalar(
            select(LoginSession).where(
                LoginSession.token_hash == hash_token(token),
                LoginSession.expires_at > utc_now(),
            )
        )
        if session:
            return session.user
    raise HTTPException(401, "Please log in")


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_moderator(user: CurrentUser) -> User:
    """Allow only moderators; other logged-in users get 403."""
    if user.role != "moderator":
        raise HTTPException(403, "Moderators only")
    return user


Moderator = Annotated[User, Depends(require_moderator)]


# ---------- Endpoints ----------
@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Db):
    # The role is not accepted from the request: everyone starts as "registered".
    user = User(
        email=data.email.lower(),
        display_name=data.display_name,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered") from None
    return user


@router.post("/login", response_model=UserOut)
def login(data: LoginIn, response: Response, db: Db):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    valid = password_matches(data.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not valid:
        # Same message for both cases, so it does not reveal which emails exist.
        raise HTTPException(401, "Wrong email or password")

    token = secrets.token_urlsafe(32)
    db.add(
        LoginSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utc_now() + SESSION_LIFETIME,
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
    )
    return user


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    db: Db,
    token: Annotated[Optional[str], Cookie(alias=COOKIE_NAME)] = None,
) -> None:
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == hash_token(token)))
        db.commit()
    response.delete_cookie(COOKIE_NAME, httponly=True, secure=COOKIE_SECURE, samesite="lax")


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user