import asyncio
import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app.config import Config, load_config
from app.db import repos
from app.db.store import Database
from app.errors import ApiError
from app.idempotency import Body, Claim, Idempotency, Replay
from app.main import DEFAULT_CONFIG_DIR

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
