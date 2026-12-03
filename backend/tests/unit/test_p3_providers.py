import asyncio
import json
import ssl
import time
from collections.abc import Iterator, Mapping
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from pydantic import BaseModel, SecretStr

from app.budget import Budget, TaskName, TokenUsage
from app.config import Config, load_config
from app.db import repos
from app.db.store import Database
from app.errors import ApiError
from app.main import DEFAULT_CONFIG_DIR
from app.providers.fetcher import FetchError, SafeFetcher
from app.providers.llm_bedrock import TOOL_NAME, Bedrock, FakeBedrock, LlmUnavailable
from app.providers.search_tavily import (
    SEARCH_URL,
    SearchResult,
    SearchUnavailable,
    Tavily,
)
from app.quotas import Quotas
from app.settings import Settings

ORIGIN = "https://hnx.vn"
URL = ORIGIN + "/disclosures/sample"
PINNED = "https://8.8.8.8"
TAVILY_KEY = SecretStr("TEST_TAVILY_KEY")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def config() -> Config:
    resolved = load_config(DEFAULT_CONFIG_DIR)
    tasks = resolved.providers.llm.tasks
    tasks = tasks.model_copy(
        update={
            key: getattr(tasks, key).model_copy(update={"max_input_tokens": 16000})
            for key in type(tasks).model_fields
        }
    )
    llm = resolved.providers.llm.model_copy(update={"tasks": tasks})
    return resolved.model_copy(
        update={"providers": resolved.providers.model_copy(update={"llm": llm})}
    )


@pytest.fixture
def budget(tmp_path: Path, config: Config) -> Iterator[Budget]:
    db = Database(
        tmp_path / "providers.db", config.app.retention, config.app.quotas.window_hours
    )
    try:
        yield Budget(db, config.providers)
    finally:
        db.close()


async def public_dns(_host: str) -> list[str]:
    return ["8.8.8.8"]


@pytest.mark.anyio
@respx.mock
async def test_fetch_returns_raw_metadata_pins_ip_and_loads_project_ca(
    config: Config, budget: Budget
) -> None:
    names: list[str] = []

    async def resolve(host: str) -> list[str]:
        names.append(host)
        return ["8.8.8.8", "2001:4860:4860::8888"]

    respx.get(PINNED + "/disclosures/sample").mock(
        return_value=httpx.Response(302, headers={"Location": "/files/document"})
    )
    body = b"%PDF-1.7\nfixture bytes"
    response = respx.get(PINNED + "/files/document").mock(
        return_value=httpx.Response(
            200, content=body, headers={"Content-Type": "application/octet-stream"}
        )
    )
    fetch = SafeFetcher(config.app, config.sources, budget, resolver=resolve)
    result = await fetch.fetch(URL, search_urls={URL})
    assert (result.body, result.content_type, result.final_url) == (
        body,
        "application/octet-stream",
        ORIGIN + "/files/document",
    )
    assert names == ["hnx.vn"]
    assert response.calls.last.request.headers["Host"] == "hnx.vn"
    assert response.calls.last.request.extensions["sni_hostname"] == "hnx.vn"
    assert response.calls.last.request.headers["Accept-Encoding"] == "identity"
    assert fetch.verify.check_hostname and fetch.verify.verify_mode == ssl.CERT_REQUIRED
    ca_base = SafeFetcher(config.app, config.sources, budget, extra_ca_bundle=None)
    assert (
        fetch.verify.cert_store_stats()["x509_ca"]
        > ca_base.verify.cert_store_stats()["x509_ca"]
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [
        "http://hnx.vn/disclosure",
        "https://127.0.0.1/disclosure",
        "https://10.0.0.1/disclosure",
        "https://hnx.vn:8443/disclosure",
        "https://user@hnx.vn/disclosure",
        "https://example.org/disclosure",
    ],
)
async def test_fetch_rejects_untrusted_url_before_dns(
    config: Config, budget: Budget, url: str
) -> None:
    async def forbidden(_host: str) -> list[str]:
        pytest.fail("A rejected URL reached DNS")

    fetch = SafeFetcher(config.app, config.sources, budget, resolver=forbidden)
    with pytest.raises(FetchError, match="fetch_blocked"):
        await fetch.fetch(url, search_urls={url})
    with pytest.raises(FetchError, match="fetch_blocked"):
        await fetch.fetch(URL, search_urls=set())


@pytest.mark.anyio
@respx.mock
async def test_redirect_is_revalidated_and_stops_on_private_address(
    config: Config, budget: Budget
) -> None:
    async def resolve(host: str) -> list[str]:
        return ["8.8.8.8"] if host == "hnx.vn" else ["8.8.8.8", "127.0.0.1"]

    respx.get(PINNED + "/disclosures/sample").mock(
        return_value=httpx.Response(
            302, headers={"location": "https://vsdc.vn/blocked"}
        )
    )
    fetch = SafeFetcher(config.app, config.sources, budget, resolver=resolve)
    with pytest.raises(FetchError, match="fetch_blocked"):
        await fetch.fetch(URL, search_urls={URL})
    assert respx.calls.call_count == 1


@pytest.mark.anyio
@respx.mock
async def test_fetch_limits_redirects_and_body(config: Config, budget: Budget) -> None:
    redirect = respx.get(PINNED + "/disclosures/sample").mock(
        return_value=httpx.Response(302, headers={"location": URL})
    )
    fetch = SafeFetcher(config.app, config.sources, budget, resolver=public_dns)
    with pytest.raises(FetchError, match="fetch_blocked"):
        await fetch.fetch(URL, search_urls={URL})
    assert redirect.call_count == 4

    small_app = config.app.model_copy(
        update={"html": config.app.html.model_copy(update={"max_bytes": 8})}
    )
    fetch = SafeFetcher(small_app, config.sources, budget, resolver=public_dns)
    redirect.mock(
        return_value=httpx.Response(
            200, text="123456789", headers={"content-type": "text/html"}
        )
    )
    with pytest.raises(FetchError, match="source_unreadable"):
        await fetch.fetch(URL, search_urls={URL})


@pytest.mark.anyio
async def test_dns_timeout_and_kill_switch_stop_fetch(
    config: Config, budget: Budget
) -> None:
    calls = 0

    async def resolve(_host: str) -> list[str]:
        nonlocal calls
        calls += 1
        await asyncio.sleep(10)
        return []

    fast = config.app.model_copy(
        update={
            "timeouts_s": config.app.timeouts_s.model_copy(update={"fetch_total": 0.01})
        }
    )
    fetch = SafeFetcher(fast, config.sources, budget, resolver=resolve)
    with pytest.raises(FetchError, match="timeout"):
        await fetch.fetch(URL, search_urls={URL})
    assert (await budget.usage_today())[0]["state"] == "kept"
    await budget.set_kill_switch(True)
    with pytest.raises(ApiError, match="busy") as failure:
        await fetch.fetch(URL, search_urls={URL})
    assert failure.value.reason == "kill_switch"
    assert calls == 1


def test_longest_allowlisted_domain_wins(config: Config) -> None:
    candidate = config.sources.match_host("www.nongnghiep.hoaphat.com.vn")
    assert candidate is not None and candidate.entity is not None
    assert candidate.entity.ticker == "HPA"
    assert config.sources.match_host("not-hoaphat.com.vn") is None


@pytest.mark.anyio
@respx.mock
async def test_tavily_sends_basic_bounded_search_and_preserves_raw_text(
    config: Config, budget: Budget
) -> None:
    route = respx.post(SEARCH_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "https://ssc.gov.vn/page",
                        "title": "Primary",
                        "raw_content": "FULL TEXT",
                        "content": "snippet",
                    },
                    {"url": "https://example.org/foreign", "title": "Outside"},
                    {"url": "http://ssc.gov.vn/insecure", "title": "Insecure"},
                ],
            },
        )
    )
    client = Tavily(
        config.app, config.providers.search, config.sources, budget, TAVILY_KEY
    )
    assert await client.search(
        "SSC disclosure", allowed_domains=frozenset({"ssc.gov.vn"})
    ) == [SearchResult("https://ssc.gov.vn/page", "Primary", "FULL TEXT")]
    request = route.calls.last.request
    data = json.loads(request.content)
    assert request.headers["authorization"] == f"Bearer {TAVILY_KEY.get_secret_value()}"
    assert data["include_raw_content"] == "text"
    assert data["search_depth"] == "basic" and data["max_results"] == 5
    assert data["include_domains"] == ["ssc.gov.vn"]
    assert data["query"] == "SSC disclosure"


@pytest.mark.anyio
@respx.mock
async def test_tavily_errors_are_redacted_and_timeout_reservation_is_kept(
    config: Config, budget: Budget
) -> None:
    route = respx.post(SEARCH_URL).mock(
        side_effect=httpx.ReadTimeout("TEST_TAVILY_KEY")
    )
    client = Tavily(
        config.app, config.providers.search, config.sources, budget, TAVILY_KEY
    )
    with pytest.raises(SearchUnavailable, match="search_failed") as error:
        await client.search("QUERY_SENTINEL")
    assert "TEST_TAVILY_KEY" not in str(error.value)
    assert (await budget.usage_today())[0]["state"] == "kept"
    await budget.set_kill_switch(True)
    with pytest.raises(ApiError, match="busy"):
        await client.search("QUERY_SENTINEL")
    assert route.call_count == 1


class Value(BaseModel):
    count: int


def valid_response(count: int) -> dict[str, object]:
    return {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "content": [{"toolUse": {"name": TOOL_NAME, "input": {"count": count}}}]
            }
        },
        "usage": {"inputTokens": 120, "outputTokens": 20},
    }


class FakeRuntime:
    def __init__(self, responses: list[Mapping[str, object]]) -> None:
        self.responses = iter(responses)
        self.payloads: list[dict[str, object]] = []

    def converse(self, **payload: object) -> Mapping[str, object]:
        self.payloads.append(payload)
        return next(self.responses)


@pytest.mark.anyio
async def test_bedrock_retries_schema_once_and_settles_each_attempt(
    config: Config, budget: Budget
) -> None:
    first = valid_response(1)
    first["stopReason"] = "max_tokens"
    runtime = FakeRuntime([first, valid_response(2)])
    timeouts: list[float] = []

    def factory(timeout: float) -> FakeRuntime:
        timeouts.append(timeout)
        return runtime

    adapter = Bedrock(config.app, config.providers.llm, budget, factory)
    result = await adapter.generate(
        "extract", "system", "Vietnamese synthetic request", Value
    )
    assert result.value.count == 2 and result.usage == TokenUsage(120, 20)
    assert timeouts == [config.app.timeouts_s.extract] * 2
    assert len(runtime.payloads) == 2
    assert runtime.payloads[0]["toolConfig"] == {
        "tools": [
            {
                "toolSpec": {
                    "name": TOOL_NAME,
                    "description": "Return the structured output.",
                    "inputSchema": {"json": Value.model_json_schema()},
                },
            }
        ],
        "toolChoice": {"tool": {"name": TOOL_NAME}},
    }
    assert runtime.payloads[0]["inferenceConfig"] == {
        "maxTokens": config.providers.llm.tasks.extract.max_output_tokens
    }
    assert (await budget.usage_today())[0]["calls"] == 2
    assert (await budget.usage_today())[0]["state"] == "settled"


@pytest.mark.anyio
async def test_bedrock_never_dispatches_to_ineligible_or_oversize_input(
    config: Config, budget: Budget
) -> None:
    def forbidden(_timeout: float) -> FakeRuntime:
        pytest.fail("An ineligible call instantiated Bedrock")

    ineligible = config.providers.llm.model_copy(update={"trains_on_input": True})
    adapter = Bedrock(config.app, ineligible, budget, forbidden)
    tasks: tuple[TaskName, ...] = ("extract", "evidence", "explain", "reflect")
    for task in tasks:
        with pytest.raises(LlmUnavailable):
            await adapter.generate(task, "system", "user", Value)

    adapter = Bedrock(config.app, config.providers.llm, budget, forbidden)
    with pytest.raises(LlmUnavailable):
        await adapter.generate("extract", "system", "x" * 20000, Value)
    assert await budget.usage_today() == []


@pytest.mark.anyio
async def test_bedrock_timeout_is_conservative_and_never_retries(
    config: Config, budget: Budget
) -> None:
    class SlowRuntime:
        def converse(self, **_payload: object) -> Mapping[str, object]:
            time.sleep(0.08)
            return valid_response(1)

    calls = 0

    def factory(_timeout: float) -> SlowRuntime:
        nonlocal calls
        calls += 1
        return SlowRuntime()

    app = config.app.model_copy(
        update={
            "timeouts_s": config.app.timeouts_s.model_copy(update={"extract": 0.02}),
        }
    )
    adapter = Bedrock(app, config.providers.llm, budget, factory)
    with pytest.raises(LlmUnavailable):
        await adapter.generate("extract", "system", "user", Value)
    assert calls == 1
    assert (await budget.usage_today())[0]["state"] == "kept"


@pytest.mark.anyio
async def test_fake_bedrock_needs_no_provider_or_credentials() -> None:
    model = FakeBedrock([{"count": 9}])
    generation = await model.generate("reflect", "system", "reason", Value)
    assert generation.value.count == 9 and model.calls == ["reflect"]


@pytest.mark.anyio
async def test_bedrock_uses_one_sdk_attempt_and_the_configured_bearer(
    config: Config, budget: Budget, monkeypatch: pytest.MonkeyPatch
) -> None:
    from botocore.awsrequest import AWSResponse  # type: ignore[import-untyped]
    from botocore.httpsession import URLLib3Session  # type: ignore[import-untyped]

    token = SecretStr("TEST_BEDROCK_BEARER")
    calls: list[tuple[str, str]] = []

    class MockRaw:
        def __init__(self, data: dict[str, object]) -> None:
            self.data = data

        def stream(self, _size: int | None = None) -> Iterator[bytes]:
            yield json.dumps(self.data).encode()

    def send(_session: object, request: object) -> object:
        prepared = vars(request)
        headers = prepared["headers"]
        value = headers["Authorization"]
        if isinstance(value, bytes):
            value = value.decode()
        calls.append((prepared["url"], value))
        if len(calls) == 1:
            status, body = 200, valid_response(4)
        else:
            status, body = 500, {"message": "Transient fixture failure"}
        return AWSResponse(
            prepared["url"], status, {"content-type": "application/json"}, MockRaw(body)
        )

    monkeypatch.setattr(URLLib3Session, "send", send)
    settings = Settings(aws_bearer_token_bedrock=token)
    adapter = Bedrock.from_settings(config.app, config.providers.llm, budget, settings)
    result = await adapter.generate("extract", "system", "user", Value)
    assert result.value.count == 4
    assert len(calls) == 1
    assert calls[0][1] == f"Bearer {token.get_secret_value()}"
    assert calls[0][0].startswith("https://bedrock-runtime.")
    with pytest.raises(LlmUnavailable):
        await adapter.generate("extract", "system", "user", Value)
    assert len(calls) == 2


@pytest.mark.anyio
async def test_fetch_rejects_ipv6_site_local_dns(
    config: Config, budget: Budget
) -> None:
    async def resolve(_host: str) -> list[str]:
        return ["fec0::1"]

    def forbidden_http(_request: httpx.Request) -> httpx.Response:
        pytest.fail("A non-public DNS result reached the HTTP transport")

    fetcher = SafeFetcher(
        config.app,
        config.sources,
        budget,
        resolver=resolve,
        transport=httpx.MockTransport(forbidden_http),
    )
    with pytest.raises(FetchError, match="fetch_blocked"):
        await fetcher.fetch(URL, search_urls={URL})


@pytest.mark.anyio
async def test_fetch_rechecks_kill_switch_after_dns(
    config: Config, budget: Budget
) -> None:
    started = asyncio.Event()
    resume = asyncio.Event()

    async def resolve(_host: str) -> list[str]:
        started.set()
        await resume.wait()
        return ["8.8.8.8"]

    def forbidden_http(_request: httpx.Request) -> httpx.Response:
        pytest.fail("The HTTP request started after the kill switch was enabled")

    fetcher = SafeFetcher(
        config.app,
        config.sources,
        budget,
        resolver=resolve,
        transport=httpx.MockTransport(forbidden_http),
    )
    operation = asyncio.create_task(fetcher.fetch(URL, search_urls={URL}))
    await asyncio.wait_for(started.wait(), timeout=1)
    await budget.set_kill_switch(True)
    resume.set()
    with pytest.raises(ApiError) as error:
        await operation
    assert error.value.reason == "kill_switch"


@pytest.mark.anyio
@respx.mock
async def test_tavily_discards_raw_content_for_fetch_sources(
    config: Config, budget: Budget
) -> None:
    respx.post(SEARCH_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "\nhttps://ssc.gov.vn/invalid",
                        "title": "Bad URL",
                        "raw_content": "discard",
                    },
                    {
                        "url": URL,
                        "title": "Primary",
                        "raw_content": "Unused search text",
                    },
                ],
            },
        )
    )
    tavily = Tavily(
        config.app, config.providers.search, config.sources, budget, TAVILY_KEY
    )
    assert await tavily.search("exchange disclosure") == [
        SearchResult(URL, "Primary", None)
    ]


@pytest.mark.anyio
async def test_unconfigured_bedrock_does_not_reserve_or_charge_reflection(
    config: Config, budget: Budget, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unexpected_sdk() -> object:
        pytest.fail("Missing credentials must be rejected before SDK initialization")

    monkeypatch.setattr("boto3.session.Session", unexpected_sdk)
    settings = Settings(
        aws_bearer_token_bedrock=SecretStr(""),
        aws_access_key_id=None,
        aws_secret_access_key=None,
    )
    quotas = Quotas(budget.db, config.app)
    charged_budget = Budget(budget.db, config.providers, quotas=quotas)
    now = datetime.now(UTC)
    session_id = "test-session"
    async with budget.db.transaction(now=now) as connection:
        repos.insert_session(connection, session_id, now, now + timedelta(hours=24))

    adapter = Bedrock.from_settings(
        config.app, config.providers.llm, charged_budget, settings
    )
    with pytest.raises(LlmUnavailable):
        await adapter.generate(
            "reflect", "system", "reason", Value, reflection_session=session_id
        )
    assert await charged_budget.usage_today() == []
    async with budget.db.read() as connection:
        assert (
            connection.execute("SELECT COUNT(*) FROM quota_charges").fetchone()[0] == 0
        )
