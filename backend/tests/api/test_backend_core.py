import hashlib
import json
import sqlite3
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from pydantic import BaseModel, SecretStr

from app.db.store import utc_timestamp
from app.main import create_app
from app.session import COOKIE_NAME, LEGACY_COOKIE_NAME
from app.settings import Settings

ORIGIN = "https://refina.example"


@pytest.fixture
def test_site(tmp_path: Path) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "test.db"
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><title>refina</title>", encoding="utf-8"
    )
    (assets / "index-HASH.js").write_text("export {};", encoding="utf-8")
    app = create_app(
        settings=Settings(
            environment="production",
            public_origin=ORIGIN,
            db_path=db_path,
            tavily_api_key=SecretStr("KEY_SENTINEL"),
        ),
        frontend_dir=dist,
    )

    class WriteBody(BaseModel):
        count: int

    # Exercise the same middleware and error handlers future POST routes use.
    @app.post("/api/test-write")
    async def test_write(request: Request, body: WriteBody) -> dict[str, int]:
        assert request.state.session_id
        return {"count": body.count}

    @app.get("/api/test-failure")
    async def test_failure() -> None:
        raise RuntimeError("KEY_SENTINEL")

    with TestClient(app, base_url=ORIGIN) as client:
        yield client, db_path


def test_only_page_get_creates_session_and_cookie_is_secure(
    test_site: tuple[TestClient, Path],
) -> None:
    client, db_path = test_site
    assert client.head("/").status_code == 200
    assert client.get("/healthz").status_code == 200
    assert client.get("/assets/index-HASH.js").status_code == 200
    with closing(sqlite3.connect(db_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM sessions").fetchone() == (0,)

    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-cache"
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=lax" in cookie
    assert "Path=/" in cookie
    assert "Max-Age=86400" in cookie
    token = client.cookies[COOKIE_NAME]

    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT id, created_at, expires_at FROM sessions"
        ).fetchone()
        assert row[0] == hashlib.sha256(token.encode()).hexdigest()
        created_at = datetime.fromisoformat(row[1])
        expires_at = datetime.fromisoformat(row[2])
        assert expires_at - created_at == timedelta(hours=24)

        assert "set-cookie" not in client.get("/index.html").headers
        assert connection.execute("SELECT expires_at FROM sessions").fetchone() == (
            row[2],
        )


def test_existing_session_cookie_is_renamed_without_extending_expiry(
    test_site: tuple[TestClient, Path],
) -> None:
    client, path = test_site
    assert client.get("/").status_code == 200
    token = client.cookies[COOKIE_NAME]
    client.cookies.clear()
    client.cookies.set(LEGACY_COOKIE_NAME, token, domain="refina.example", path="/")

    with closing(sqlite3.connect(path)) as connection:
        before = connection.execute("SELECT id, expires_at FROM sessions").fetchall()
    assert (
        client.post(
            "/api/test-write", headers={"Origin": ORIGIN}, json={"count": 1}
        ).status_code
        == 200
    )

    upgraded = client.get("/")
    assert upgraded.status_code == 200
    assert client.cookies[COOKIE_NAME] == token
    assert LEGACY_COOKIE_NAME not in client.cookies
    assert any(
        cookie.startswith(f"{LEGACY_COOKIE_NAME}=") and "Max-Age=0" in cookie
        for cookie in upgraded.headers.get_list("set-cookie")
    )
    with closing(sqlite3.connect(path)) as connection:
        assert (
            connection.execute("SELECT id, expires_at FROM sessions").fetchall()
            == before
        )


def test_writes_require_allowed_origin_and_existing_session(
    test_site: tuple[TestClient, Path],
) -> None:
    client, db_path = test_site
    rejected = client.post(
        "/api/test-write",
        headers={"Origin": "http://localhost:5173"},
        json={"count": 1},
    )
    assert rejected.status_code == 403
    assert rejected.json() == {
        "error": {"code": "origin_rejected", "message_key": "error.origin_rejected"}
    }

    missing = client.post(
        "/api/test-write", headers={"Origin": ORIGIN}, json={"count": 1}
    )
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "no_session"

    with closing(sqlite3.connect(db_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM sessions").fetchone() == (0,)

    client.get("/")
    assert client.post("/api/test-write", json={"count": 1}).status_code == 403
    duplicate = client.post(
        "/api/test-write",
        headers=[("Origin", ORIGIN), ("Origin", ORIGIN)],
        json={"count": 1},
    )
    assert duplicate.status_code == 403
    accepted = client.post(
        "/api/test-write", headers={"Origin": ORIGIN}, json={"count": 1}
    )
    assert accepted.status_code == 200


def test_default_vite_origin_can_reset_a_development_session(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text(
        "<!doctype html><title>refina</title>", encoding="utf-8"
    )
    app = create_app(
        settings=Settings(
            environment="development", public_origin=None, db_path=tmp_path / "test.db"
        ),
        frontend_dir=dist,
    )
    vite_origin = "http://localhost:5173"
    with TestClient(app, base_url=vite_origin) as client:
        assert client.get("/").status_code == 200
        assert (
            client.delete("/api/session", headers={"Origin": vite_origin}).status_code
            == 204
        )


def test_expired_session_is_rejected_and_get_issues_a_new_cookie(
    test_site: tuple[TestClient, Path],
) -> None:
    client, db_path = test_site
    client.get("/")
    token = client.cookies[COOKIE_NAME]
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute(
            "UPDATE sessions SET expires_at = ?",
            (utc_timestamp(datetime.now(UTC) - timedelta(seconds=1)),),
        )

    assert client.delete("/api/session", headers={"Origin": ORIGIN}).status_code == 401
    assert client.cookies[COOKIE_NAME] == token
    assert client.get("/").status_code == 200
    assert client.cookies[COOKIE_NAME] != token


def test_reset_deletes_owned_rows_and_keeps_usage_and_quota_charges(
    test_site: tuple[TestClient, Path],
) -> None:
    client, db_path = test_site
    client.get("/")
    token = client.cookies[COOKIE_NAME]
    session = hashlib.sha256(token.encode()).hexdigest()
    now = utc_timestamp(datetime.now(UTC))
    expires_at = utc_timestamp(datetime.now(UTC) + timedelta(hours=24))
    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute(
                "INSERT INTO sessions (id, created_at, expires_at) VALUES ('other', ?, ?)",
                (now, expires_at),
            )
            connection.executemany(
                "INSERT INTO snapshots (id, session_id, digest, state, started_at, expires_at) "
                "VALUES (?, ?, 'digest', 'done', ?, ?)",
                [
                    ("own", session, now, expires_at),
                    ("other", "other", now, expires_at),
                ],
            )
            connection.execute(
                "INSERT INTO idempotency "
                "(session_id, endpoint, key, request_digest, state, started_at, expires_at) "
                "VALUES (?, 'review', 'key', 'digest', 'done', ?, ?)",
                (session, now, expires_at),
            )
            connection.execute(
                "INSERT INTO quota_charges (kind, subject, created_at) VALUES ('review_session', ?, ?)",
                (session, now),
            )
            connection.execute(
                "INSERT INTO usage (provider, task, day, reserved_cost, state, created_at) "
                "VALUES ('bedrock', 'extract', ?, 0.01, 'settled', ?)",
                (now[:10], now),
            )

        response = client.delete("/api/session", headers={"Origin": ORIGIN})
        assert response.status_code == 204
        assert response.content == b""
        assert "Max-Age=0" in response.headers["set-cookie"]
        assert COOKIE_NAME not in client.cookies
        assert connection.execute("SELECT id FROM sessions").fetchall() == [("other",)]
        assert connection.execute("SELECT id FROM snapshots").fetchall() == [("other",)]
        assert connection.execute("SELECT COUNT(*) FROM idempotency").fetchone() == (0,)
        assert connection.execute("SELECT COUNT(*) FROM quota_charges").fetchone() == (
            1,
        )
        assert connection.execute("SELECT COUNT(*) FROM usage").fetchone() == (1,)

    replay = client.delete(
        "/api/session", headers={"Origin": ORIGIN, "Cookie": f"{COOKIE_NAME}={token}"}
    )
    assert replay.status_code == 401


def test_concurrent_resets_succeed_once(test_site: tuple[TestClient, Path]) -> None:
    client, _ = test_site
    assert client.get("/").status_code == 200
    token = client.cookies[COOKIE_NAME]
    headers = {"Origin": ORIGIN, "Cookie": f"{COOKIE_NAME}={token}"}

    def reset() -> int:
        return int(client.delete("/api/session", headers=headers).status_code)

    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(reset) for _ in range(2)]
        assert sorted(request.result() for request in requests) == [204, 401]


def test_static_cache_and_api_precedence(test_site: tuple[TestClient, Path]) -> None:
    client, _ = test_site
    asset = client.get("/assets/index-HASH.js")
    assert asset.status_code == 200
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    conditional = client.get(
        "/assets/index-HASH.js", headers={"If-None-Match": asset.headers["etag"]}
    )
    assert conditional.status_code == 304
    assert conditional.headers["cache-control"] == asset.headers["cache-control"]
    assert "set-cookie" not in asset.headers

    for path in ("/api/unknown", "/api/session"):
        response = client.get(path)
        assert response.status_code in {404, 405}
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert "script-src 'self'" in response.headers["content-security-policy"]
        assert "set-cookie" not in response.headers


def test_health_checks_writability_without_creating_a_session(
    test_site: tuple[TestClient, Path],
) -> None:
    client, db_path = test_site
    healthy = client.get("/healthz")
    assert healthy.json() == {"status": "ok", "db": "ok"}
    assert "set-cookie" not in healthy.headers

    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute(
            "CREATE TRIGGER refuse_update BEFORE UPDATE ON meta "
            "BEGIN SELECT RAISE(ABORT, 'unwritable'); END"
        )
    unavailable = client.get("/healthz")
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "db_unavailable"


def test_request_logging_and_generic_errors_do_not_expose_input(
    test_site: tuple[TestClient, Path], caplog: pytest.LogCaptureFixture
) -> None:
    client, _ = test_site
    client.get("/")
    token = client.cookies[COOKIE_NAME]
    invalid = client.post(
        "/api/test-write?value=QUERY_SENTINEL",
        headers={"Origin": ORIGIN},
        json={"count": "BODY_SENTINEL"},
    )
    assert invalid.status_code == 422
    assert "BODY_SENTINEL" not in invalid.text

    failure = client.get(
        "/api/test-failure", headers={"X-Request-ID": "HEADER_SENTINEL"}
    )
    assert failure.status_code == 500
    request_id = failure.headers["x-request-id"]
    assert failure.json() == {
        "error": {
            "code": "internal_error",
            "message_key": "error.internal_error",
            "request_id": request_id,
        }
    }

    assert client.get("/api/PATH_SENTINEL").status_code == 404
    logs = [
        record.getMessage()
        for record in caplog.records
        if record.name == "refina.requests"
    ]
    captured = "\n".join(logs)
    assert all(
        value not in captured
        for value in (
            token,
            "KEY_SENTINEL",
            "BODY_SENTINEL",
            "QUERY_SENTINEL",
            "HEADER_SENTINEL",
            "PATH_SENTINEL",
        )
    )
    records = [json.loads(line) for line in logs]
    record = next(record for record in records if record["request_id"] == request_id)
    assert record == {
        "request_id": request_id,
        "endpoint": "/api/test-failure",
        "status": 500,
        "error_code": "internal_error",
        "timings_ms": record["timings_ms"],
    }
