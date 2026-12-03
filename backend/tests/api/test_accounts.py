"""F8 acceptance tests with a mocked Google (no network)."""

import asyncio
import json
import sqlite3
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.accounts import Google
from app.api import lessons
from app.config import load_config
from app.db.store import Database
from app.learning.lesson import LessonResult, write_lesson
from app.main import DEFAULT_CONFIG_DIR, create_app
from app.session import COOKIE_NAME
from app.settings import Settings

ORIGIN = "https://refina.example"
CLIENT_ID = "test-client.apps.googleusercontent.com"
SUB = "1234567890-google-sub"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
HEADERS = {"Origin": ORIGIN}
DB_PATHS: dict[int, Path] = {}


@dataclass
class FakeGoogle:
    """Token endpoint that returns an ID token built by the test."""

    claims: dict[str, Any] = field(default_factory=dict)
    signing_key: Any = KEY
    status: int = 200
    nonce: str | None = None
    forms: list[dict[str, list[str]]] = field(default_factory=list)

    def handler(self, request: httpx.Request) -> httpx.Response:
        form = parse_qs(request.content.decode())
        self.forms.append(form)
        now = int(time.time())
        claims = {
            "iss": "https://accounts.google.com",
            "aud": CLIENT_ID,
            "sub": SUB,
            "iat": now,
            "exp": now + 300,
            "nonce": self.nonce,
            "email": "never-stored@example.com",
            "name": "Never Stored",
            **self.claims,
        }
        token = jwt.encode(claims, self.signing_key, algorithm="RS256")
        return httpx.Response(
            self.status, json={"id_token": token, "access_token": "at-secret"}
        )


def settings(tmp_path: Path, *, google: bool = True) -> Settings:
    extra: dict[str, Any] = (
        {
            "google_client_id": CLIENT_ID,
            "google_client_secret": SecretStr("client-secret"),
            "account_key_secret": SecretStr("account-key-secret"),
        }
        if google
        else {}
    )
    return Settings(
        environment="production",
        public_origin=ORIGIN,
        db_path=tmp_path / "t.db",
        ip_hash_salt=SecretStr("salt"),
        **extra,
    )


@pytest.fixture
def fake() -> FakeGoogle:
    return FakeGoogle()


@pytest.fixture
def client(tmp_path: Path, fake: FakeGoogle) -> Iterator[TestClient]:
    app_settings = settings(tmp_path)
    config = load_config(DEFAULT_CONFIG_DIR)

    async def keys(_token: str) -> Any:
        return KEY.public_key()

    google = Google(
        app_settings,
        config.app,
        http=httpx.AsyncClient(transport=httpx.MockTransport(fake.handler)),
        keys=keys,
    )
    app = create_app(
        settings=app_settings, frontend_dir=tmp_path / "dist", google=google
    )
    with TestClient(app, base_url=ORIGIN, follow_redirects=False) as test_client:
        DB_PATHS[id(test_client)] = app_settings.db_path
        yield test_client


def db_rows(client: TestClient, sql: str, *args: object) -> list[tuple[Any, ...]]:
    path = DB_PATHS[id(client)]
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute(sql, args).fetchall()


def guest(client: TestClient) -> str:
    client.get("/api/scenarios")
    token = client.cookies.get(COOKIE_NAME)
    assert isinstance(token, str)
    return token


def start(client: TestClient, fake: FakeGoogle) -> dict[str, list[str]]:
    response = client.get("/api/auth/google/start")
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["scope"] == ["openid"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["prompt"] == ["select_account"]
    assert query["redirect_uri"] == [f"{ORIGIN}/api/auth/google/callback"]
    fake.nonce = query["nonce"][0]
    return query


def sign_in(client: TestClient, fake: FakeGoogle) -> httpx.Response:
    query = start(client, fake)
    response: httpx.Response = client.get(
        "/api/auth/google/callback", params={"state": query["state"][0], "code": "c"}
    )
    return response


def add_guest_completion(client: TestClient) -> None:
    path = DB_PATHS[id(client)]
    session_id = db_rows(client, "SELECT id FROM sessions WHERE account_id IS NULL")[0][
        0
    ]
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            "INSERT INTO completions (session_id, scenario_id, choice, allocation_pct, "
            "created_at) VALUES (?, 'scenario_a', 'wait', 0, '2000-01-01')",
            (session_id,),
        )


def test_guest_me_and_unconfigured_signin(tmp_path: Path) -> None:
    app = create_app(
        settings=settings(tmp_path, google=False), frontend_dir=tmp_path / "dist"
    )
    with TestClient(app, base_url=ORIGIN, follow_redirects=False) as client:
        guest(client)
        assert client.get("/api/me").json() == {
            "signed_in": False,
            "signin_available": False,
            "retention": {"signed_in_session_days": 30, "inactive_account_days": 90},
            "store_reasons": None,
            "store_reasons_answered": None,
            "created_at": None,
        }
        response = client.get("/api/auth/google/start")
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "signin_unavailable"


def test_start_requires_a_session(client: TestClient) -> None:
    response = client.get("/api/auth/google/start")
    assert response.status_code == 401


def test_valid_callback_creates_account_merges_and_rotates(
    client: TestClient, fake: FakeGoogle
) -> None:
    old_token = guest(client)
    add_guest_completion(client)
    response = sign_in(client, fake)
    assert response.status_code == 302
    assert response.headers["location"] == "/#/path"
    new_token = client.cookies.get(COOKIE_NAME)
    assert new_token and new_token != old_token
    assert fake.forms[0]["code_verifier"] and fake.forms[0]["client_secret"]
    accounts = db_rows(client, "SELECT id, key FROM accounts")
    assert len(accounts) == 1
    account_id, key = accounts[0]
    assert key != SUB and len(key) == 64
    assert db_rows(client, "SELECT account_id FROM sessions") == [(account_id,)]
    assert db_rows(client, "SELECT account_id, session_id FROM completions") == [
        (account_id, None)
    ]
    assert db_rows(client, "SELECT COUNT(*) FROM signin_states") == [(0,)]
    me = client.get("/api/me").json()
    assert me["signed_in"] is True and me["store_reasons"] is False
    assert me["store_reasons_answered"] is False


def test_database_holds_no_email_name_token_or_sub(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    sign_in(client, fake)
    path = DB_PATHS[id(client)]
    client.close()
    data = Path(path).read_bytes() + (
        Path(f"{path}-wal").read_bytes() if Path(f"{path}-wal").exists() else b""
    )
    for secret in (SUB, "never-stored", "Never Stored", "at-secret", "eyJ"):
        assert secret.encode() not in data


def test_second_signin_reuses_the_account(client: TestClient, fake: FakeGoogle) -> None:
    guest(client)
    sign_in(client, fake)
    client.post("/api/auth/sign-out", headers=HEADERS)
    client.cookies.clear()
    guest(client)
    sign_in(client, fake)
    assert db_rows(client, "SELECT COUNT(*) FROM accounts") == [(1,)]


@pytest.mark.parametrize(
    "case",
    ["wrong_state", "wrong_nonce", "wrong_aud", "expired", "bad_signature", "reused"],
)
def test_bad_callbacks_fail_and_keep_the_guest(
    client: TestClient, fake: FakeGoogle, case: str
) -> None:
    token = guest(client)
    add_guest_completion(client)
    query = start(client, fake)
    state = query["state"][0]
    if case == "wrong_state":
        state = "x" * 43
    elif case == "wrong_nonce":
        fake.claims["nonce"] = "other"
    elif case == "wrong_aud":
        fake.claims["aud"] = "other-client"
    elif case == "expired":
        fake.claims["exp"] = int(time.time()) - 600
        fake.claims["iat"] = int(time.time()) - 1200
    elif case == "bad_signature":
        fake.signing_key = OTHER_KEY
    elif case == "reused":
        # The first use succeeds and rotates the session; replaying it fails.
        first = client.get(
            "/api/auth/google/callback", params={"state": state, "code": "c"}
        )
        assert first.headers["location"] == "/#/path"
        response = client.get(
            "/api/auth/google/callback", params={"state": state, "code": "c"}
        )
        assert response.headers["location"] == "/#/path?signin=failed"
        return
    response = client.get(
        "/api/auth/google/callback", params={"state": state, "code": "c"}
    )
    assert response.headers["location"] == "/#/path?signin=failed"
    assert client.cookies.get(COOKIE_NAME) == token
    assert db_rows(client, "SELECT COUNT(*) FROM accounts") == [(0,)]
    assert db_rows(
        client, "SELECT COUNT(*) FROM completions WHERE session_id IS NOT NULL"
    ) == [(1,)]


def test_state_from_another_session_is_rejected(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    query = start(client, fake)
    client.cookies.clear()
    guest(client)
    response = client.get(
        "/api/auth/google/callback", params={"state": query["state"][0], "code": "c"}
    )
    assert response.headers["location"] == "/#/path?signin=failed"


def test_reason_storage_consent_and_turning_it_off(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    sign_in(client, fake)
    assert (
        client.put("/api/me/settings", json={"store_reasons": True}).status_code == 403
    )
    response = client.put(
        "/api/me/settings", json={"store_reasons": True}, headers=HEADERS
    )
    assert response.json() == {"store_reasons": True}
    account_id = db_rows(client, "SELECT id FROM accounts")[0][0]
    path = DB_PATHS[id(client)]
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            "INSERT INTO completions (account_id, scenario_id, choice, allocation_pct, "
            "reason_preset, reason_text, created_at) "
            "VALUES (?, 'scenario_a', 'allocate', 50, 'r1', 'lý do', '2000-01-01')",
            (account_id,),
        )
    client.put("/api/me/settings", json={"store_reasons": False}, headers=HEADERS)
    assert client.get("/api/me").json()["store_reasons_answered"] is True
    assert db_rows(client, "SELECT reason_preset, reason_text FROM completions") == [
        (None, None)
    ]


def test_guest_settings_and_export_need_sign_in(client: TestClient) -> None:
    guest(client)
    response = client.put(
        "/api/me/settings", json={"store_reasons": True}, headers=HEADERS
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_signed_in"
    assert client.get("/api/me/export").status_code == 401


def test_export_has_only_this_accounts_data(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    sign_in(client, fake)
    account_id = db_rows(client, "SELECT id FROM accounts")[0][0]
    path = DB_PATHS[id(client)]
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            "INSERT INTO accounts (id, key, notice_version, notice_at, created_at, "
            "last_signin_at) VALUES ('other', 'k2', 1, 'x', 'x', '2999-01-01')"
        )
        for owner in (account_id, "other"):
            connection.execute(
                "INSERT INTO completions (account_id, scenario_id, choice, "
                "allocation_pct, created_at) VALUES (?, ?, 'wait', 0, 'x')",
                (owner, f"scenario_{'a' if owner == account_id else 'b'}"),
            )
    response = client.get("/api/me/export")
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    data = json.loads(response.content)
    assert [c["scenario_id"] for c in data["completions"]] == ["scenario_a"]
    assert "key" not in data["account"]


def add_guest_generated(client: TestClient) -> dict[str, Any]:
    scenario_id = "gen_" + "1" * 32
    topic_id = "topic_exclusive_tip"
    reflection = {"reflection": "Compare the evidence.", "question": "What is missing?"}
    scenario = {
        "id": scenario_id,
        "order": 9,
        "topic": topic_id,
        "title": "Fictional example",
        "label": "generated.label",
        "setup": [{"kind": "note", "author": "Lan", "text": "A fictional note."}],
        "evidence": [],
        "returns": {"favourable": "0.1", "adverse": "-0.2"},
        "reasons": [{"id": "r1", "text": "Inspect the evidence."}],
        "curated": dict.fromkeys(("wait", "decline", "allocate"), reflection),
        "names": ["Fictional Company", "Fictional Group", "Lan", "Nam"],
    }
    session_id = db_rows(client, "SELECT id FROM sessions WHERE account_id IS NULL")[0][
        0
    ]
    created_at = "2099-01-01T00:00:00+00:00"
    habit_id = "large_share"
    with closing(sqlite3.connect(DB_PATHS[id(client)])) as connection, connection:
        connection.execute(
            "INSERT INTO generated_scenarios "
            "(id, session_id, topic_id, habit_id, scenario_json, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                scenario_id,
                session_id,
                topic_id,
                habit_id,
                json.dumps(scenario),
                created_at,
            ),
        )
    return {
        "id": scenario_id,
        "topic_id": topic_id,
        "habit_id": habit_id,
        "scenario_json": scenario,
        "created_at": created_at,
    }


def test_generated_scenario_follows_account_through_merge_export_reset_and_delete(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    generated = add_guest_generated(client)
    url = f"/api/generated-scenarios/{generated['id']}"
    before_signin = client.get(url)
    assert before_signin.status_code == 200
    assert sign_in(client, fake).status_code == 302
    assert client.get(url).json() == before_signin.json()
    assert client.get("/api/me/export").json()["generated_scenarios"] == [generated]

    assert client.delete("/api/session", headers=HEADERS).status_code == 204
    assert client.get(url).status_code == 404
    assert db_rows(
        client, "SELECT session_id, account_id FROM generated_scenarios"
    ) == [(None, db_rows(client, "SELECT id FROM accounts")[0][0])]
    guest(client)
    assert sign_in(client, fake).status_code == 302
    assert client.get(url).json() == before_signin.json()
    assert client.delete("/api/me", headers=HEADERS).status_code == 204
    assert client.get(url).status_code == 404
    assert db_rows(client, "SELECT id FROM generated_scenarios") == []


@pytest.mark.parametrize("expire", [False, True], ids=["reset", "expiry"])
def test_generated_scenario_is_deleted_with_guest_session(
    client: TestClient, expire: bool
) -> None:
    guest(client)
    generated = add_guest_generated(client)
    if expire:
        with closing(sqlite3.connect(DB_PATHS[id(client)])) as connection, connection:
            connection.execute("UPDATE sessions SET expires_at = '2000-01-01'")
        guest(client)
    else:
        assert client.delete("/api/session", headers=HEADERS).status_code == 204
    assert db_rows(client, "SELECT id FROM generated_scenarios") == []
    assert client.get(f"/api/generated-scenarios/{generated['id']}").status_code == 404


@pytest.mark.parametrize("remove", ["/api/session", "/api/me"])
def test_late_lesson_cannot_restore_deleted_progress(
    client: TestClient,
    fake: FakeGoogle,
    monkeypatch: pytest.MonkeyPatch,
    remove: str,
) -> None:
    guest(client)
    generated = add_guest_generated(client)
    if remove == "/api/me":
        assert sign_in(client, fake).status_code == 302

    entered, resume = Event(), Event()

    async def pause_lesson(**kwargs: Any) -> LessonResult:
        entered.set()
        assert await asyncio.to_thread(resume.wait, 5)
        return await write_lesson(**kwargs)

    monkeypatch.setattr(lessons, "write_lesson", pause_lesson)
    body = {
        "scenario_id": generated["id"],
        "choice": "wait",
        "virtual_budget_vnd": 2_000_000,
        "allocation_vnd": 0,
    }
    with ThreadPoolExecutor() as pool:
        pending = pool.submit(
            client.post,
            "/api/lessons",
            json=body,
            headers={**HEADERS, "Idempotency-Key": "late-lesson-after-delete"},
        )
        try:
            assert entered.wait(5)
            assert client.delete(remove, headers=HEADERS).status_code == 204
        finally:
            resume.set()
        rejected = pending.result(timeout=5)
    assert rejected.status_code == 401
    assert rejected.json()["error"]["code"] == "no_session"
    for table in ("generated_scenarios", "completions", "lessons"):
        assert db_rows(client, f"SELECT COUNT(*) FROM {table}") == [(0,)]


def test_delete_removes_account_rows_but_keeps_quota_counters(
    client: TestClient, fake: FakeGoogle
) -> None:
    guest(client)
    add_guest_completion(client)
    sign_in(client, fake)
    response = client.delete("/api/me", headers=HEADERS)
    assert response.status_code == 204
    for table in ("accounts", "completions", "sessions"):
        assert db_rows(client, f"SELECT COUNT(*) FROM {table}") == [(0,)]
    assert db_rows(
        client, "SELECT COUNT(*) FROM quota_charges WHERE kind = 'signin_ip'"
    ) == [(1,)]
    assert client.get("/api/me").json()["signed_in"] is False


def test_signin_attempts_above_the_ip_limit(client: TestClient) -> None:
    guest(client)
    limit = load_config(DEFAULT_CONFIG_DIR).app.quotas.signins_per_ip_per_hour
    for _ in range(limit):
        assert client.get("/api/auth/google/start").status_code == 302
    response = client.get("/api/auth/google/start")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "signin_quota"


@pytest.mark.anyio
async def test_inactive_accounts_are_deleted_by_bounded_cleanup(
    tmp_path: Path,
) -> None:
    config = load_config(DEFAULT_CONFIG_DIR).app
    db = Database(
        tmp_path / "c.db",
        config.retention,
        config.quotas.window_hours,
        inactive_account_days=config.accounts.inactive_account_days,
    )
    try:
        async with db.transaction() as connection:
            for account_id, last in (("old", "2000-01-01"), ("new", "2999-01-01")):
                connection.execute(
                    "INSERT INTO accounts (id, key, notice_version, notice_at, "
                    "created_at, last_signin_at) VALUES (?, ?, 1, 'x', 'x', ?)",
                    (account_id, f"k-{account_id}", f"{last}T00:00:00+00:00"),
                )
                connection.execute(
                    "INSERT INTO completions (account_id, scenario_id, choice, "
                    "allocation_pct, created_at) VALUES (?, 'scenario_a', 'wait', 0, 'x')",
                    (account_id,),
                )
        async with db.transaction():
            pass  # cleanup runs during writes
        async with db.read() as connection:
            ids = [r["id"] for r in connection.execute("SELECT id FROM accounts")]
            owners = [
                r["account_id"] for r in connection.execute("SELECT * FROM completions")
            ]
        assert ids == ["new"] and owners == ["new"]
    finally:
        db.close()
