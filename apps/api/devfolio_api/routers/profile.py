"""The user's profile: one JSON Resume document that feeds every template."""
from fastapi import APIRouter

from ..deps import DB, CurrentUser
from ..models import Profile
from ..schemas import ProfileIn, ProfileOut

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _get_or_create(db, user) -> Profile:
    profile = user.profile
    if profile is None:
        profile = Profile(user=user, data={"basics": {"name": user.display_name, "email": user.email}})
        db.add(profile)
        db.flush()
    return profile


@router.get("", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DB):
    profile = _get_or_create(db, user)
    db.commit()
    return ProfileOut(data=profile.data, updated_at=profile.updated_at)


@router.put("", response_model=ProfileOut)
def put_profile(data: ProfileIn, user: CurrentUser, db: DB):
    profile = _get_or_create(db, user)
    profile.data = data.data
    db.commit()
    db.refresh(profile)
    return ProfileOut(data=profile.data, updated_at=profile.updated_at)
