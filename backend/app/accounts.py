"""Optional Google sign-in and minimal accounts (F8, ARCHITECTURE §4.4, §5.4).

Only the Google subject identifier is used, and only as an HMAC with a server
secret. No email, name, picture or Google token is stored or logged.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt

from .config import AppConfig
from .db.store import utc_timestamp
from .settings import Settings

AUTHORIZATION_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ("https://accounts.google.com", "accounts.google.com")
CALLBACK_PATH = "/api/auth/google/callback"

type KeyResolver = Callable[[str], Awaitable[Any]]


class SigninFailed(Exception):
    """Any sign-in problem; the reason is never shown or logged with token data."""


@dataclass(frozen=True)
class SigninStart:
    state: str
    nonce: str
    code_verifier: str
    url: str


def _challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _default_resolver() -> KeyResolver:
    client = jwt.PyJWKClient(JWKS_URL, cache_keys=True)

    async def resolve(token: str) -> Any:
        key = await asyncio.to_thread(client.get_signing_key_from_jwt, token)
        return key.key

    return resolve


class Google:
    def __init__(
        self,
        settings: Settings,
        config: AppConfig,
        *,
        http: httpx.AsyncClient | None = None,
        keys: KeyResolver | None = None,
    ) -> None:
        self.client_id = settings.google_client_id
        secret = settings.google_client_secret
        self._client_secret = None if secret is None else secret.get_secret_value()
        self._timeout = config.timeouts_s.google
        self._http = http
        self._keys = keys
        self.configured = settings.google_configured

    def start(self, redirect_uri: str) -> SigninStart:
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(64)
        query = urlencode(
            {
                "client_id": self.client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": "openid",
                "state": state,
                "nonce": nonce,
                "code_challenge": _challenge(verifier),
                "code_challenge_method": "S256",
                "prompt": "select_account",
            }
        )
        return SigninStart(state, nonce, verifier, f"{AUTHORIZATION_URL}?{query}")

    async def subject(
        self, *, code: str, code_verifier: str, redirect_uri: str, nonce: str
    ) -> str:
        """Exchange the code and verify the ID token; return ``sub`` only."""
        if not self.configured or self.client_id is None:
            raise SigninFailed()
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": code_verifier,
            "redirect_uri": redirect_uri,
            "client_id": self.client_id,
            "client_secret": self._client_secret or "",
        }
        try:
            if self._http is not None:
                response = await self._http.post(
                    TOKEN_URL, data=form, timeout=self._timeout
                )
            else:
                async with httpx.AsyncClient(trust_env=False) as client:
                    response = await client.post(
                        TOKEN_URL, data=form, timeout=self._timeout
                    )
        except httpx.HTTPError:
            raise SigninFailed() from None
        if response.status_code != 200:
            raise SigninFailed()
        try:
            id_token = response.json()["id_token"]
        except (ValueError, KeyError, TypeError):
            raise SigninFailed() from None
        if not isinstance(id_token, str):
            raise SigninFailed()
        resolver = self._keys or _default_resolver()
        try:
            key = await resolver(id_token)
            claims = jwt.decode(
                id_token,
                key=key,
                algorithms=["RS256"],
                audience=self.client_id,
                options={"require": ["iss", "aud", "exp", "iat", "sub"]},
            )
        except (jwt.PyJWTError, httpx.HTTPError, OSError):
            raise SigninFailed() from None
        if claims.get("iss") not in ISSUERS or not hmac.compare_digest(
            str(claims.get("nonce", "")), nonce
        ):
            raise SigninFailed()
        sub = claims.get("sub")
        if not isinstance(sub, str) or not sub:
            raise SigninFailed()
        return sub


def account_key(settings: Settings, sub: str) -> str:
    secret = settings.account_key_secret
    if secret is None:
        raise SigninFailed()
    return hmac.new(
        secret.get_secret_value().encode(), sub.encode(), hashlib.sha256
    ).hexdigest()


def find_or_create_account(
    connection: sqlite3.Connection, key: str, config: AppConfig, now: datetime
) -> str:
    timestamp = utc_timestamp(now)
    row = connection.execute("SELECT id FROM accounts WHERE key = ?", (key,)).fetchone()
    if row is not None:
        connection.execute(
            "UPDATE accounts SET last_signin_at = ? WHERE id = ?",
            (timestamp, row["id"]),
        )
        return str(row["id"])
    account_id = secrets.token_hex(16)
    connection.execute(
        "INSERT INTO accounts (id, key, notice_version, notice_at, created_at, "
        "last_signin_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            account_id,
            key,
            config.accounts.notice_version,
            timestamp,
            timestamp,
            timestamp,
        ),
    )
    return account_id


def merge_guest(
    connection: sqlite3.Connection, *, guest_session: str, account_id: str
) -> None:
    """Move a guest session's progress into the account (F8 “Merge”).

    Guests never have stored reasons, so nothing to clear there.
    """
    for table in ("completions", "lessons", "generated_scenarios"):
        connection.execute(
            f"UPDATE {table} SET account_id = ?, session_id = NULL "
            "WHERE session_id = ?",
            (account_id, guest_session),
        )


def move_reviews(
    connection: sqlite3.Connection, *, old_session: str, new_session: str
) -> None:
    """Keep the user's private review snapshots across session rotation."""
    connection.execute(
        "UPDATE snapshots SET session_id = ? WHERE session_id = ?",
        (new_session, old_session),
    )


def set_store_reasons(
    connection: sqlite3.Connection,
    account_id: str,
    value: bool,
    config: AppConfig,
    now: datetime,
) -> None:
    connection.execute(
        "UPDATE accounts SET store_reasons = ?, store_reasons_version = ?, "
        "store_reasons_at = ? WHERE id = ?",
        (
            int(value),
            config.accounts.store_reasons_version,
            utc_timestamp(now),
            account_id,
        ),
    )
    if not value:
        connection.execute(
            "UPDATE completions SET reason_preset = NULL, reason_text = NULL "
            "WHERE account_id = ?",
            (account_id,),
        )


def export_account(connection: sqlite3.Connection, account_id: str) -> dict[str, Any]:
    """Everything F8 “What is stored” holds for this account, nothing else."""
    account = connection.execute(
        "SELECT created_at, last_signin_at, notice_version, notice_at, store_reasons, "
        "store_reasons_version, store_reasons_at FROM accounts WHERE id = ?",
        (account_id,),
    ).fetchone()
    completions = connection.execute(
        "SELECT scenario_id, choice, allocation_pct, reason_preset, reason_text, "
        "created_at FROM completions WHERE account_id = ? ORDER BY id",
        (account_id,),
    ).fetchall()
    lessons = connection.execute(
        "SELECT id, scenario_id, topic_id, mode, fallback_reason, lesson_json, "
        "question_ids, created_at FROM lessons WHERE account_id = ? ORDER BY created_at",
        (account_id,),
    ).fetchall()
    answers = connection.execute(
        "SELECT q.lesson_id, q.question_id, q.topic_id, q.option_id, q.correct, "
        "q.created_at FROM quiz_answers q JOIN lessons l ON l.id = q.lesson_id "
        "WHERE l.account_id = ? ORDER BY q.created_at",
        (account_id,),
    ).fetchall()
    generated = connection.execute(
        "SELECT id, topic_id, habit_id, scenario_json, created_at "
        "FROM generated_scenarios WHERE account_id = ? ORDER BY created_at, id",
        (account_id,),
    ).fetchall()
    return {
        "account": {
            **dict(account),
            "store_reasons": bool(account["store_reasons"]),
            "identifier": "keyed hash of the Google account identifier (not exported)",
        },
        "completions": [dict(row) for row in completions],
        "lessons": [
            {
                **dict(row),
                "lesson_json": json.loads(row["lesson_json"]),
                "question_ids": json.loads(row["question_ids"]),
            }
            for row in lessons
        ],
        "quiz_answers": [
            {**dict(row), "correct": bool(row["correct"])} for row in answers
        ],
        "generated_scenarios": [
            {**dict(row), "scenario_json": json.loads(row["scenario_json"])}
            for row in generated
        ],
        "exported_at": utc_timestamp(datetime.now(UTC)),
    }
