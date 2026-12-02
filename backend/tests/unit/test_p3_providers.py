import asyncio
import ssl
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import respx
from app.budget import Budget
from app.config import Config, load_config
from app.db.store import Database
from app.errors import ApiError
from app.main import DEFAULT_CONFIG_DIR
from app.providers.fetcher import FetchError, SafeFetcher
from pydantic import SecretStr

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
