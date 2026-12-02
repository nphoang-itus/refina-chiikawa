"""Account settings, export and deletion (F8 “Account sheet”)."""

import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, StrictBool

from ..accounts import export_account, set_store_reasons
from ..config import Config
from ..db.store import Database, delete_account_rows
from ..errors import ApiError, ErrorEnvelope
from ..runs import RunRegistry
from ..session import Owner, clear_cookie, optional_owner, require_owner
from ..settings import Settings

router = APIRouter(prefix="/api")

NOT_SIGNED_IN: dict[int | str, dict[str, Any]] = {401: {"model": ErrorEnvelope}}


class MeResponse(BaseModel):
    signed_in: bool
    signin_available: bool
    store_reasons: bool | None = None
    created_at: str | None = None


class SettingsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    store_reasons: StrictBool


class SettingsResponse(BaseModel):
    store_reasons: bool


async def _signed_in(request: Request) -> tuple[Owner, str]:
    owner = await require_owner(request)
    if owner.account_id is None:
        raise ApiError(401, "not_signed_in", "error.not_signed_in")
    return owner, owner.account_id


@router.get("/me")
async def me(request: Request) -> MeResponse:
    settings: Settings = request.state.settings
    available = settings.google_configured
    owner = await optional_owner(request)
    if owner is None or owner.account_id is None:
        return MeResponse(signed_in=False, signin_available=available)
    db: Database = request.state.db
    async with db.read() as connection:
        row = connection.execute(
            "SELECT store_reasons, created_at FROM accounts WHERE id = ?",
            (owner.account_id,),
        ).fetchone()
    if row is None:
        return MeResponse(signed_in=False, signin_available=available)
    return MeResponse(
        signed_in=True,
        signin_available=available,
        store_reasons=bool(row["store_reasons"]),
        created_at=row["created_at"],
    )


@router.put(
    "/me/settings",
    responses={**NOT_SIGNED_IN, 403: {"model": ErrorEnvelope}},
)
async def update_settings(request: Request, body: SettingsRequest) -> SettingsResponse:
    _, account_id = await _signed_in(request)
    config: Config = request.state.config
    db: Database = request.state.db
    async with db.transaction() as connection:
        set_store_reasons(
            connection, account_id, body.store_reasons, config.app, datetime.now(UTC)
        )
    return SettingsResponse(store_reasons=body.store_reasons)


@router.get("/me/export", responses=NOT_SIGNED_IN)
async def export(request: Request) -> Response:
    _, account_id = await _signed_in(request)
    db: Database = request.state.db
    async with db.read() as connection:
        data = export_account(connection, account_id)
    return Response(
        json.dumps(data, ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="finmirror-data.json"'},
    )


@router.delete(
    "/me",
    status_code=204,
    responses={**NOT_SIGNED_IN, 403: {"model": ErrorEnvelope}},
)
async def delete_me(request: Request) -> Response:
    owner, account_id = await _signed_in(request)
    db: Database = request.state.db
    async with db.transaction() as connection:
        sessions = [
            row["id"]
            for row in connection.execute(
                "SELECT id FROM sessions WHERE account_id = ?", (account_id,)
            )
        ]
        delete_account_rows(connection, account_id)
    registry: RunRegistry = request.state.reviews
    for session_id in {owner.session_id, *sessions}:
        registry.cancel_session(session_id)
    response = Response(status_code=204)
    settings: Settings = request.state.settings
    clear_cookie(response, settings)
    return response
