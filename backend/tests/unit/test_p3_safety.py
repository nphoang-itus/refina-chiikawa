import asyncio
import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import cast

import httpx
import pytest
import yaml  # type: ignore[import-untyped]
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send
from uvicorn._types import ASGI3Application
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.budget import Budget, TokenUsage
from app.config import Config, ProvidersConfig, load_config
from app.db import repos
from app.db.store import Database
from app.errors import ApiError
from app.guardrails.recommendation_filter import RecommendationFilter
from app.idempotency import Body, Claim, Idempotency, Replay
from app.main import DEFAULT_CONFIG_DIR
from app.ops import main as ops_main
from app.quotas import Quotas, client_subject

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


def bounded_providers(config: Config) -> ProvidersConfig:
    tasks = config.providers.llm.tasks
    bounded = tasks.model_copy(
        update={
            name: getattr(tasks, name).model_copy(update={"max_input_tokens": 16000})
            for name in type(tasks).model_fields
        }
    )
    return config.providers.model_copy(
        update={"llm": config.providers.llm.model_copy(update={"tasks": bounded})}
    )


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
async def test_llm_budget_reserves_atomically_and_keeps_uncertain_cost(
    db: Database, config: Config
) -> None:
    providers = bounded_providers(config)
    cap = providers.model_copy(
        update={"llm": providers.llm.model_copy(update={"daily_cap_usd": 0.016})}
    )
    budget = Budget(db, cap)

    results = await asyncio.gather(
        budget.reserve("bedrock", task="extract"),
        budget.reserve("bedrock", task="extract"),
        return_exceptions=True,
    )
    successful = [result for result in results if not isinstance(result, BaseException)]
    assert len(successful) == 1
    assert [error.reason for error in results if isinstance(error, ApiError)] == [
        "budget"
    ]
    await budget.settle(successful[0])
    assert (await budget.usage_today())[0]["state"] == "kept"
    with pytest.raises(ApiError, match="busy") as blocked:
        await budget.reserve("bedrock", task="extract")
    assert blocked.value.reason == "budget"


@pytest.mark.anyio
async def test_settled_usage_frees_budget_and_caps_search_calls(
    db: Database, config: Config
) -> None:
    providers = bounded_providers(config)
    providers = providers.model_copy(
        update={
            "llm": providers.llm.model_copy(update={"daily_cap_usd": 0.016}),
            "search": providers.search.model_copy(update={"daily_cap_calls": 1}),
        }
    )
    budget = Budget(db, providers)
    initial = await budget.reserve("bedrock", task="extract")
    await budget.settle(initial, tokens=TokenUsage(10, 10))
    await budget.reserve("bedrock", task="extract")
    search = await budget.reserve("tavily")
    await budget.settle(search, certain=True)
    with pytest.raises(ApiError, match="busy") as blocked:
        await budget.reserve("tavily")
    assert blocked.value.reason == "budget"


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
async def test_reflection_quota_charged_in_same_reservation(
    db: Database, config: Config
) -> None:
    await seed_sessions(db)
    quotas = Quotas(
        db,
        config.app.model_copy(
            update={
                "quotas": config.app.quotas.model_copy(
                    update={"reflections_per_session": 1}
                ),
            }
        ),
    )
    budget = Budget(db, bounded_providers(config), quotas=quotas)
    await budget.reserve("bedrock", task="reflect", reflection_session=IDS[0])
    with pytest.raises(ApiError, match="reflection_quota"):
        await budget.reserve("bedrock", task="reflect", reflection_session=IDS[0])
    # A schema retry uses its own reservation but belongs to the same reflection.
    await budget.reserve("bedrock", task="reflect")


@pytest.mark.anyio
async def test_toggle_affects_existing_connection(
    tmp_path: Path, config: Config
) -> None:
    path = tmp_path / "shared.db"
    first = Database(path, config.app.retention, config.app.quotas.window_hours)
    second = Database(path, config.app.retention, config.app.quotas.window_hours)
    try:
        reader = Budget(first, bounded_providers(config))
        writer = Budget(second, config.providers)
        assert not await reader.kill_switch()
        await writer.set_kill_switch(True)
        for provider in ("fetch", "tavily"):
            with pytest.raises(ApiError, match="busy") as blocked:
                await reader.reserve(provider)
            assert blocked.value.reason == "kill_switch"
        with pytest.raises(ApiError, match="busy") as llm_blocked:
            await reader.reserve("bedrock", task="extract")
        assert llm_blocked.value.reason == "kill_switch"
        await writer.set_kill_switch(False)
        await reader.reserve("tavily")
    finally:
        second.close()
        first.close()


def test_ops_cli_changes_flag_and_reports_usage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("REFINA_ENV", "development")
    monkeypatch.setenv("REFINA_DB_PATH", str(tmp_path / "ops.db"))
    for args, expected in (
        (["kill-switch", "status"], "off"),
        (["kill-switch", "on"], "on"),
        (["kill-switch", "status"], "on"),
        (["usage"], "[]"),
    ):
        monkeypatch.setattr("sys.argv", ["ops", *args])
        assert ops_main() == 0
        assert capsys.readouterr().out.strip() == expected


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


def test_filter_uses_existing_f6_fixture(config: Config) -> None:
    cases = yaml.safe_load(
        (Path(__file__).parents[1] / "fixtures" / "filter_cases.yaml").read_text()
    )
    detector = RecommendationFilter(config.filter)
    assert all(detector.rejects(value) for value in cases["caught"])
    assert not any(detector.rejects(value) for value in cases["passes"])
    assert detector.rejects("NÊN \n MUA")
    assert detector.rejects("HoSE chấp thuận niêm yết, bạn nên mua.")
    assert not detector.rejects("FOMOlogy")
    assert not detector.rejects("Tham lambert")


@pytest.mark.anyio
async def test_default_bedrock_reservations_use_each_approved_token_cap(
    db: Database, config: Config
) -> None:
    budget = Budget(db, config.providers)
    assert config.providers.llm.tasks.extract.max_input_tokens == 16000
    assert config.providers.llm.tasks.evidence.max_input_tokens == 96000
    assert config.providers.llm.tasks.explain.max_input_tokens == 32000
    assert config.providers.llm.tasks.reflect.max_input_tokens == 16000

    await budget.reserve("bedrock", task="extract")
    await budget.reserve("bedrock", task="evidence")
    await budget.reserve("bedrock", task="explain")
    await budget.reserve("bedrock", task="reflect")
    async with db.read() as connection:
        costs = dict(connection.execute("SELECT task, reserved_cost FROM usage"))
    assert costs == pytest.approx(
        {
            "extract": 0.01334,
            "evidence": 0.04953,
            "explain": 0.015832,
            "reflect": 0.007916,
        }
    )
