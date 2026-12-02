import sqlite3
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from ..db.store import Database
from ..errors import ApiError, ErrorEnvelope

router = APIRouter()


class HealthStatus(BaseModel):
    status: Literal["ok"] = "ok"
    db: Literal["ok"] = "ok"


@router.get("/healthz", responses={503: {"model": ErrorEnvelope}})
async def health(request: Request) -> HealthStatus:
    db: Database = request.state.db
    try:
        async with db.transaction(cleanup=False) as connection:
            updated = connection.execute(
                "UPDATE meta SET value = value WHERE key = 'schema_version'"
            )
            if updated.rowcount != 1:
                raise sqlite3.DatabaseError("Missing schema version")
    except sqlite3.Error:
        raise ApiError(503, "db_unavailable", "error.db_unavailable") from None
    return HealthStatus()
