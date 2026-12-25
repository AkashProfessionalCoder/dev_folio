"""Sign up, sign in and sign out. Sessions are an httpOnly cookie (or a Bearer token for scripts)."""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import or_, select

from ..config import get_settings
from ..deps import DB, CurrentUser, OptionalUser
from ..models import Profile, User
from ..ratelimit import auth_limiter
from ..schemas import LoginIn, RegisterIn, UserOut
from ..security import create_session_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session(response: Response, user: User) -> str:
    settings = get_settings()
    token = create_session_token(user.id)
    response.set_cookie(
        settings.session_cookie,
        token,
        max_age=settings.jwt_ttl_minutes * 60,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/",
    )
    return token


@router.post("/register", response_model=UserOut, status_code=201, dependencies=[Depends(auth_limiter)])
def register(data: RegisterIn, response: Response, db: DB):
    clash = db.scalar(select(User).where(or_(User.email == data.email.lower(), User.username == data.username)))
    if clash:
        field = "email" if clash.email == data.email.lower() else "username"
        raise HTTPException(status.HTTP_409_CONFLICT, f"That {field} is already registered")
    user = User(
        email=data.email.lower(),
        username=data.username,
        display_name=data.display_name or data.username,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    # Every account starts with a profile in JSON Resume shape.
    # The sign-in email stays private; the person adds a public contact email if they want one.
    db.add(Profile(user=user, data={"basics": {"name": user.display_name, "profiles": []}}))
    db.commit()
    _set_session(response, user)
    return user


@router.post("/login", response_model=UserOut, dependencies=[Depends(auth_limiter)])
def login(data: LoginIn, response: Response, db: DB):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    # Same message either way, so the endpoint doesn't reveal which emails exist.
    if user is None or not verify_password(user.password_hash, data.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is wrong")
    _set_session(response, user)
    return user


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(get_settings().session_cookie, path="/")


@router.get("/session")
def session(user: OptionalUser) -> dict:
    """The signed-in user or null, always 200: lets the web app check sign-in without a 401 in the console."""
    return {"user": UserOut.model_validate(user).model_dump(mode="json") if user else None}


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.post("/token", dependencies=[Depends(auth_limiter)])
def token(data: LoginIn, db: DB):
    """Bearer token for scripts and the CLI. Same rules as /login."""
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not verify_password(user.password_hash, data.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email or password is wrong")
    return {"access_token": create_session_token(user.id), "token_type": "bearer"}
