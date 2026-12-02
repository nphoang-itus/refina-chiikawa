from pathlib import Path

import httpx
import pytest
import respx
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import BaseModel, SecretStr

from app.errors import ApiError
from app.main import create_app
from app.providers.search_tavily import SEARCH_URL, SearchUnavailable, Tavily
from app.settings import Settings

ORIGIN = "https://finmirror.example"
AWS_KEY = "FAKE_RUNTIME_KEY_FOR_SECRET_SCAN"
SEARCH_KEY = "FAKE_SEARCH_KEY_FOR_SECRET_SCAN"
BODY_TEXT = "PRIVATE_INPUT_SENTINEL_FOR_SECRET_SCAN"
QUERY_TEXT = "DERIVED_QUERY_SENTINEL_FOR_SECRET_SCAN"


class Input(BaseModel):
    text: str


@respx.mock
def test_p3_provider_failures_redact_credentials_text_and_query(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>FinMirror</title>")
    app = create_app(
        frontend_dir=dist,
        settings=Settings(
            environment="production",
            public_origin=ORIGIN,
            db_path=dist / "secret-scan.db",
            aws_bearer_token_bedrock=SecretStr(AWS_KEY),
            tavily_api_key=SecretStr(SEARCH_KEY),
        ),
    )

    @app.post("/api/provider-scan")
    async def scan(request: Request, body: Input) -> None:
        assert body.text == BODY_TEXT
        tavily: Tavily = request.state.tavily
        try:
            await tavily.search(QUERY_TEXT)
        except SearchUnavailable:
            raise ApiError(503, "busy", "check.busy", reason="ai_unavailable") from None

    outbound = respx.post(SEARCH_URL).mock(
        side_effect=httpx.ReadTimeout(
            f"{AWS_KEY} {SEARCH_KEY} {BODY_TEXT} {QUERY_TEXT}"
        )
    )
    with TestClient(app, base_url=ORIGIN) as client:
        assert client.get("/").status_code == 200
        response = client.post(
            "/api/provider-scan", headers={"Origin": ORIGIN}, json={"text": BODY_TEXT}
        )
    assert outbound.call_count == 1
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "busy"
    assert "check.busy" in response.text
    stream = capsys.readouterr()
    captured = (
        stream.out
        + stream.err
        + "\n".join(record.getMessage() for record in caplog.records)
    )
    assert "provider-scan" in captured
    for secret in (AWS_KEY, SEARCH_KEY, BODY_TEXT, QUERY_TEXT):
        assert secret not in response.text
        assert secret not in captured
