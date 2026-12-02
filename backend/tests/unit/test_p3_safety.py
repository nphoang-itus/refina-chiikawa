import asyncio
import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

import httpx
import pytest
from app.config import Config, load_config
from app.db import repos
from app.db.store import Database
from app.errors import ApiError
from app.idempotency import Body, Claim, Idempotency, Replay
from app.main import DEFAULT_CONFIG_DIR
from app.quotas import Quotas, client_subject
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send
from uvicorn._types import ASGI3Application
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

KEY = "0123456789abcdef"
IDS = [hashlib.sha256(str(index).encode()).hexdigest() for index in range(10)]
IP_A, IP_B = ("a" * 64, "b" * 64)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def config() -> Config:
    return load_config(DEFAULT_CONFIG_DIR)


@pytest.fixture
def db(tmp_path: Path, config: Config) -> Iterator[Database]:
    store = Database(
        tmp_path / "test.db", config.app.retention, config.app.quotas.window_hours
    )
    try:
        yield store
    finally:
        store.close()


async def seed_sessions(db: Database, now: datetime | None = None) -> None:
    current = now or datetime.now(UTC)
    async with db.transaction(now=current) as connection:
        for session_id in IDS:
            repos.insert_session(
                connection, session_id, current, current + timedelta(hours=24)
            )


@pytest.mark.anyio
async def test_idempotency_pending_replay_conflict_and_scope(
    db: Database, config: Config
) -> None:
    await seed_sessions(db)
    service = Idempotency(db, config.app)

    results = await asyncio.gather(
        service.begin(IDS[0], "practice", KEY, {"budget": 500}),
        service.begin(IDS[0], "practice", KEY, {"budget": 500}),
        return_exceptions=True,
    )
    claims = [result for result in results if isinstance(result, Claim)]
    assert len(claims) == 1
    assert [error.code for error in results if isinstance(error, ApiError)] == [
        "pending"
    ]
    replay = Replay(200, {"virtual_amount": 500})
    assert await service.finish(claims[0], replay)
    assert await service.begin(IDS[0], "practice", KEY, {"budget": 500}) == replay

    with pytest.raises(ApiError, match="idempotency_conflict"):
        await service.begin(IDS[0], "practice", KEY, {"budget": 700})
    with pytest.raises(ApiError, match="idempotency_key_required"):
        await service.begin(IDS[0], "practice", "bad+key", {})
    assert isinstance(
        await service.begin(IDS[0], "recheck", KEY, {}, path_id="one"), Claim
    )
    assert isinstance(
        await service.begin(IDS[0], "recheck", KEY, {}, path_id="two"), Claim
    )
    assert isinstance(await service.begin(IDS[1], "practice", KEY, {}), Claim)


@pytest.mark.anyio
async def test_review_digest_uses_p5_normalization(
    db: Database, config: Config
) -> None:
    await seed_sessions(db)
    service = Idempotency(db, config.app)
    original: Body = {"text": "  Tho\u0302ng báo  thử.\r\n  ", "ai_consent": True}
    canonical: Body = {"ai_consent": True, "text": "Thông báo thử."}
    claim = await service.begin(IDS[0], "review", KEY, original)
    assert isinstance(claim, Claim)
    with pytest.raises(ApiError, match="pending"):
        await service.begin(IDS[0], "review", KEY, canonical)


@pytest.mark.anyio
async def test_stale_and_failed_idempotency_never_repeat(
    db: Database, config: Config
) -> None:
    start = datetime.now(UTC)
    await seed_sessions(db, start)
    service = Idempotency(db, config.app)
    pending = await service.begin(IDS[0], "practice", KEY, {"a": 1, "b": 2}, now=start)
    assert isinstance(pending, Claim)
    later = start + timedelta(
        seconds=config.app.timeouts_s.reflect + config.app.idempotency.pending_grace_s
    )
    result = await service.begin(IDS[0], "practice", KEY, {"b": 2, "a": 1}, now=later)
    assert result == Replay(
        500, {"error": {"code": "interrupted", "message_key": "error.interrupted"}}
    )
    assert not await service.finish(pending, Replay(200, {}), now=later)
    assert (
        await service.begin(IDS[0], "practice", KEY, {"a": 1, "b": 2}, now=later)
        == result
    )
    retry = await service.begin(
        IDS[0], "practice", "retry0123456789abcd", {}, now=later
    )
    assert isinstance(retry, Claim)
    failure = Replay(
        422, {"error": {"code": "invalid", "message_key": "error.invalid_request"}}
    )
    assert await service.finish(retry, failure, now=later)
    assert await service.begin(IDS[0], "practice", retry.key, {}, now=later) == failure


@pytest.mark.anyio
async def test_usage_only_charges_stored_reviews_and_reserves_ip_slots(
    db: Database, config: Config
) -> None:
    await seed_sessions(db)
    quotas = Quotas(
        db,
        config.app.model_copy(
            update={
                "quotas": config.app.quotas.model_copy(
                    update={"reviews_per_ip": 1, "reviews_per_session": 1}
                ),
            }
        ),
    )
    slot = await quotas.acquire_review(IDS[0], IP_A)
    with pytest.raises(ApiError, match="review_running"):
        await quotas.acquire_review(IDS[0], IP_B)
    with pytest.raises(ApiError, match="ip_quota"):
        await quotas.acquire_review(IDS[1], IP_A)
    async with db.read() as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM quota_charges").fetchone()[0] == 0
        )
    quotas.release_review(slot)
    still_available = await quotas.acquire_review(IDS[1], IP_A)
    async with db.transaction() as connection:
        quotas.charge_stored_review(connection, still_available)
    quotas.release_review(still_available)
    with pytest.raises(ApiError, match="session_quota"):
        await quotas.acquire_review(IDS[1], IP_B)
    with pytest.raises(ApiError, match="ip_quota"):
        await quotas.acquire_review(IDS[0], IP_A)


@pytest.mark.anyio
async def test_review_capacity_waits_then_reuses_slot(
    db: Database, config: Config
) -> None:
    await seed_sessions(db)
    quotas = Quotas(
        db,
        config.app.model_copy(
            update={
                "review": config.app.review.model_copy(
                    update={"capacity_wait_s": 0.05}
                ),
            }
        ),
    )
    running = [await quotas.acquire_review(session_id, IP_A) for session_id in IDS[:4]]
    waiting = asyncio.create_task(quotas.acquire_review(IDS[4], IP_A))
    await asyncio.sleep(0)
    assert not waiting.done()
    quotas.release_review(running.pop())
    running.append(await waiting)
    with pytest.raises(ApiError, match="busy") as timeout:
        await quotas.acquire_review(IDS[5], IP_A)
    assert timeout.value.reason == "capacity"
    for slot in running:
        quotas.release_review(slot)
    quotas.release_review(await quotas.acquire_review(IDS[5], IP_A))


@pytest.mark.anyio
async def test_peers_are_salted_and_only_server_trusted_headers_take_effect() -> None:
    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        request = Request(scope, receive)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send(
            {
                "type": "http.response.body",
                "body": client_subject(request, b"test-salt").encode(),
            }
        )

    proxy = ProxyHeadersMiddleware(
        cast(ASGI3Application, app), trusted_hosts=["192.0.2.1"]
    )
    for trusted, peer in ((True, "192.0.2.1"), (False, "192.0.2.2")):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=cast(ASGIApp, proxy), client=(peer, 1234)
            ),
            base_url="http://test",
        ) as client:
            first = await client.get("/", headers={"X-Forwarded-For": "203.0.113.1"})
            second = await client.get("/", headers={"X-Forwarded-For": "203.0.113.2"})
        assert (first.text != second.text) == trusted
        assert peer not in first.text and len(first.text) == 64
