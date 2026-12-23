from fastapi import APIRouter
from sqlalchemy import text

from ..deps import DB

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health(db: DB):
    """Liveness and database reachability. Reveals no configuration."""
    db.execute(text("select 1"))
    return {"status": "ok"}
