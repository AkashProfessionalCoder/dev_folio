from typing import Literal

from fastapi import APIRouter, Query, Response

from ..deps import DB
from ..schemas import LeaderboardOut
from ..services import leaderboard

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("/components", response_model=LeaderboardOut)
def components(
    db: DB,
    response: Response,
    period: Literal["week", "month", "all"] = "week",
    limit: int = Query(default=20, ge=1, le=100),
):
    since, entries = leaderboard.compute(db, period, limit)
    # Public and identical for everyone: let a CDN or browser cache it briefly.
    response.headers["Cache-Control"] = "public, max-age=120"
    return {"period": period, "since": since, "entries": entries}
