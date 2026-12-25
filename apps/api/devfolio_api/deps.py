"""FastAPI dependencies shared by routers."""
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from .config import get_settings
from .db import get_db
from .models import User
from .security import decode_session_token

DB = Annotated[Session, Depends(get_db)]


def _token_from_request(request: Request) -> str | None:
    cookie = request.cookies.get(get_settings().session_cookie)
    if cookie:
        return cookie
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def optional_user(request: Request, db: DB) -> User | None:
    token = _token_from_request(request)
    if not token:
        return None
    user_id = decode_session_token(token)
    if user_id is None:
        return None
    return db.get(User, user_id)


def current_user(user: Annotated[User | None, Depends(optional_user)]) -> User:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in to continue")
    return user


CurrentUser = Annotated[User, Depends(current_user)]
OptionalUser = Annotated[User | None, Depends(optional_user)]


def api_base(request: Request) -> str:
    """This API's public origin: PUBLIC_API_URL if set, otherwise the host the request came to."""
    return get_settings().public_api_url.rstrip("/") or str(request.base_url).rstrip("/")
