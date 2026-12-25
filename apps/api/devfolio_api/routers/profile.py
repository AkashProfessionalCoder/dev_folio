"""The user's profile: one JSON Resume document that feeds every template."""
from fastapi import APIRouter, Depends, HTTPException

from ..config import get_settings
from ..deps import DB, CurrentUser
from ..models import Profile
from ..ratelimit import import_limiter
from ..schemas import GitHubImportIn, GitHubImportOut, ProfileIn, ProfileOut
from ..services import github_import

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _get_or_create(db, user) -> Profile:
    profile = user.profile
    if profile is None:
        # The sign-in email stays private: a portfolio is public, so its contact email is the person's choice.
        profile = Profile(user=user, data={"basics": {"name": user.display_name}})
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


@router.post("/import/github", response_model=GitHubImportOut, dependencies=[Depends(import_limiter)])
def import_from_github(data: GitHubImportIn, user: CurrentUser, db: DB):
    """Fill empty profile fields and add projects from a public GitHub account. Returns the result unsaved,
    so the builder can show it first; nothing the user wrote is overwritten."""
    try:
        gh_user, repos = github_import.fetch(data.username.strip().lstrip("@"), api_url=get_settings().github_api_url)
    except github_import.GitHubImportError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    merged, summary = github_import.merge(_get_or_create(db, user).data, gh_user, repos, data.max_projects)
    db.commit()
    return GitHubImportOut(data=merged, filled=summary.filled, projects_added=summary.projects_added,
                           skills_added=summary.skills_added)
