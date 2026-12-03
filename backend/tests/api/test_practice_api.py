"""F2 backend acceptance tests for ``POST /api/practice`` with a fake Bedrock runtime."""

import json
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ReadTimeoutError  # type: ignore[import-untyped]
from fastapi.testclient import TestClient

from app.main import create_app
from app.providers.llm_bedrock import TOOL_NAME
from app.settings import Settings

ORIGIN = "https://refina.example"
REASON_R1 = "Nhóm nói chỉ vài người biết tin này"
BASE: dict[str, Any] = {
    "scenario_id": "scenario_a",
    "choice": "allocate",
    "virtual_budget_vnd": 2_000_000,
    "allocation_vnd": 500_000,
    # A typed reason: the only kind that reaches the AI on authored content (F2).
    "reason": {"preset_id": None, "text": REASON_R1},
    "ai_consent": True,
}


class FakeRuntime:
    """Stands in for the Bedrock runtime client; records every call."""

    def __init__(self) -> None:
        self.outputs: list[Mapping[str, object] | Exception] = []
        self.calls: list[dict[str, object]] = []

    def __call__(self, _timeout: float) -> "FakeRuntime":
        return self

    def converse(self, **payload: object) -> Mapping[str, object]:
        self.calls.append(payload)
        output = self.outputs.pop(0) if self.outputs else reply()
        if isinstance(output, Exception):
            raise output
        return {
            "output": {
                "message": {
                    "content": [{"toolUse": {"name": TOOL_NAME, "input": output}}]
                }
            },
            "stopReason": "tool_use",
            "usage": {"inputTokens": 100, "outputTokens": 50},
        }


def reply(
    span: str = "chỉ vài người biết",
    reflection: str = "Lý do dựa vào việc nhóm nói mình biết trước.",
    question: str = "Nếu tin này sai thì phần tiền ảo sẽ ra sao?",
) -> dict[str, str]:
    return {"span": span, "reflection": reflection, "question": question}


@pytest.fixture
def runtime() -> FakeRuntime:
    return FakeRuntime()


@pytest.fixture
def client(tmp_path: Path, runtime: FakeRuntime) -> Iterator[TestClient]:
    app = create_app(
        settings=Settings(
            environment="production", public_origin=ORIGIN, db_path=tmp_path / "t.db"
        ),
        frontend_dir=tmp_path / "dist",
        bedrock_client=runtime,
    )
    with TestClient(app, base_url=ORIGIN) as test_client:
        assert test_client.get("/api/scenarios").status_code == 200
        yield test_client


KEYS = iter(f"practice-key-{n:06d}" for n in range(1_000_000))


def post(client: TestClient, body: dict[str, Any], key: str | None = None) -> Any:
    return client.post(
        "/api/practice",
        json=body,
        headers={"Origin": ORIGIN, "Idempotency-Key": key or next(KEYS)},
    )


def with_(**changes: Any) -> dict[str, Any]:
    return {**BASE, **changes}


def test_consequences_and_ai_reflection(
    client: TestClient, runtime: FakeRuntime
) -> None:
    response = post(client, BASE)
    assert response.status_code == 200
    body = response.json()
    assert body["consequences"] == {
        "allocation_pct": 25.0,
        "favourable": {"return": 0.1, "allocated_vnd": 550000, "total_vnd": 2050000},
        "adverse": {"return": -0.2, "allocated_vnd": 400000, "total_vnd": 1900000},
    }
    assert (body["reflection_mode"], body["fallback_reason"]) == ("ai", None)
    assert body["reflection"]["span"] == "chỉ vài người biết"
    assert len(runtime.calls) == 1
    user_text = json.dumps(runtime.calls[0]["messages"], ensure_ascii=False)
    assert REASON_R1 in user_text


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"scenario_id": "scenario_z"}, "unknown_scenario"),
        ({"choice": "buy"}, "invalid_choice"),
        ({"virtual_budget_vnd": 2_000_000.5}, "invalid_budget"),
        ({"virtual_budget_vnd": "2000000"}, "invalid_budget"),
        ({"virtual_budget_vnd": 99_999}, "invalid_budget"),
        ({"virtual_budget_vnd": 100_000_001}, "invalid_budget"),
        ({"allocation_vnd": 1.5}, "invalid_allocation"),
        ({"allocation_vnd": 0}, "invalid_allocation"),
        ({"allocation_vnd": 2_000_001}, "invalid_allocation"),
        ({"choice": "wait", "allocation_vnd": 5}, "invalid_allocation"),
        ({"choice": "decline", "allocation_vnd": 1}, "invalid_allocation"),
        ({"reason": {"preset_id": "r1", "text": "x"}}, "invalid_reason"),
        ({"reason": {"preset_id": None, "text": None}}, "invalid_reason"),
        ({"reason": {"preset_id": "r9"}}, "invalid_reason"),
        ({"reason": {"text": "a" * 1001}}, "invalid_reason"),
        ({"reason": "r1"}, "invalid_reason"),
    ],
)
def test_validation_table(
    client: TestClient, runtime: FakeRuntime, changes: dict[str, Any], code: str
) -> None:
    response = post(client, with_(**changes))
    assert response.status_code == 422
    assert response.json()["error"] == {"code": code, "message_key": f"error.{code}"}
    assert runtime.calls == []


@pytest.mark.parametrize("choice", ["wait", "decline"])
def test_wait_and_decline_have_zero_exposure(client: TestClient, choice: str) -> None:
    body = post(client, with_(choice=choice, allocation_vnd=0, reason=None)).json()
    for side in ("favourable", "adverse"):
        assert body["consequences"][side]["allocated_vnd"] == 0
        assert body["consequences"][side]["total_vnd"] == 2_000_000
    assert (body["reflection"], body["reflection_mode"]) == (None, "none")


def test_whitespace_reason_is_no_reason(
    client: TestClient, runtime: FakeRuntime
) -> None:
    body = post(client, with_(reason={"text": "   \n "})).json()
    assert body["reflection_mode"] == "none"
    assert runtime.calls == []


def test_span_differing_in_tone_marks_and_case_returns_reason_words(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs = [reply(span="CHI VAI NGUOI BIET")]
    body = post(client, BASE).json()
    assert body["reflection_mode"] == "ai"
    assert body["reflection"]["span"] == "chỉ vài người biết"


@pytest.mark.parametrize(
    "output",
    [
        reply(span="lãi cố định"),  # not in the reason
        reply(reflection="Bạn nên mua thêm."),
        reply(reflection="Có vẻ bạn đang FOMO."),
        reply(question="Bạn sẽ chờ thêm"),  # no “?”
        reply(reflection="a" * 301),
        reply(question="a" * 200 + "?"),
    ],
)
def test_invalid_output_falls_back_to_curated_by_choice(
    client: TestClient, runtime: FakeRuntime, output: dict[str, str]
) -> None:
    runtime.outputs = [output]
    body = post(client, BASE).json()
    assert (body["reflection_mode"], body["fallback_reason"]) == (
        "curated",
        "invalid_output",
    )
    assert body["reflection"]["text"].startswith("Bạn đặt một phần tiền ảo")
    assert body["reflection"]["span"] is None


def test_schema_failure_after_one_retry_is_invalid_output(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs = [{"span": "x"}, {"reflection": 1}]
    body = post(client, BASE).json()
    assert (body["reflection_mode"], body["fallback_reason"]) == (
        "curated",
        "invalid_output",
    )
    assert len(runtime.calls) == 2


def test_unexpected_failure_is_stored_for_the_same_key(
    client: TestClient, runtime: FakeRuntime, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.practice as practice_api

    async def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(practice_api, "reflect", broken)
    first = post(client, BASE, key="broken-key-00000001")
    again = post(client, BASE, key="broken-key-00000001")
    assert first.status_code == again.status_code == 500
    assert again.json()["error"]["code"] == "internal_error"


def test_curated_for_custom_reason_uses_the_choice_entry(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs = [reply(span="không có")]
    body = post(client, with_(reason={"text": "Tôi thấy nhiều người tham gia"})).json()
    assert body["fallback_reason"] == "invalid_output"
    assert body["reflection"]["text"].startswith("Bạn đặt một phần tiền ảo")


@pytest.mark.parametrize("consent", [True, False])
@pytest.mark.parametrize(
    ("choice", "allocation", "lead"),
    [
        ("wait", 0, "Bạn chọn chờ thêm thông tin."),
        ("decline", 0, "Bạn chọn không tham gia."),
        ("allocate", 500_000, "Bạn chọn dùng một phần tiền ảo."),
    ],
)
def test_preset_reason_is_answered_from_content_without_ai(
    client: TestClient,
    runtime: FakeRuntime,
    consent: bool,
    choice: str,
    allocation: int,
    lead: str,
) -> None:
    body = post(
        client,
        with_(
            choice=choice,
            allocation_vnd=allocation,
            reason={"preset_id": "r1"},
            ai_consent=consent,
        ),
    ).json()
    assert (body["reflection_mode"], body["fallback_reason"]) == (
        "curated",
        "preset_reason",
    )
    assert body["reflection"]["text"].startswith(f"{lead} Lý do của bạn là “chỉ vài")
    assert body["reflection"]["question"].endswith("?")
    assert body["reflection"]["span"] is None
    assert runtime.calls == []


def test_no_consent_never_calls_the_llm(
    client: TestClient, runtime: FakeRuntime
) -> None:
    body = post(client, with_(ai_consent=False)).json()
    assert (body["reflection_mode"], body["fallback_reason"]) == (
        "curated",
        "no_consent",
    )
    assert runtime.calls == []


def test_provider_timeout_is_ai_unavailable(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs = [ReadTimeoutError(endpoint_url="https://bedrock.invalid")]
    body = post(client, BASE).json()
    assert (body["reflection_mode"], body["fallback_reason"]) == (
        "curated",
        "ai_unavailable",
    )


def test_kill_switch_is_ai_unavailable(
    client: TestClient, runtime: FakeRuntime, tmp_path: Path
) -> None:
    with closing(sqlite3.connect(tmp_path / "t.db")) as db:
        db.execute("INSERT INTO meta (key, value) VALUES ('kill_switch', 'on')")
        db.commit()
    body = post(client, BASE).json()
    assert body["fallback_reason"] == "ai_unavailable"
    assert runtime.calls == []


def test_reflection_quota_is_ai_unavailable(
    client: TestClient, runtime: FakeRuntime
) -> None:
    for _ in range(20):
        assert post(client, BASE).json()["reflection_mode"] == "ai"
    body = post(client, BASE).json()
    assert body["fallback_reason"] == "ai_unavailable"
    assert len(runtime.calls) == 20


def test_same_key_replays_without_a_second_call(
    client: TestClient, runtime: FakeRuntime
) -> None:
    first = post(client, BASE, key="same-key-0000000001")
    second = post(client, BASE, key="same-key-0000000001")
    assert second.status_code == 200
    assert second.json()["consequences"] == first.json()["consequences"]
    assert second.json()["reflection"]["text"] == first.json()["reflection"]["text"]
    assert len(runtime.calls) == 1
    conflict = post(client, with_(allocation_vnd=1), key="same-key-0000000001")
    assert conflict.json()["error"]["code"] == "idempotency_conflict"


def test_stored_response_holds_no_reason_words(
    client: TestClient, runtime: FakeRuntime, tmp_path: Path
) -> None:
    runtime.outputs = [reply(span="anh Bảy")]
    body = post(client, with_(reason={"text": "Tôi tin lời anh Bảy kể hôm qua"})).json()
    assert body["reflection"]["span"] == "anh Bảy"
    with closing(sqlite3.connect(tmp_path / "t.db")) as db:
        stored = " ".join(
            str(row[0]) for row in db.execute("SELECT response_json FROM idempotency")
        )
    assert stored
    assert "Bảy" not in stored


def test_missing_key_is_rejected(client: TestClient, runtime: FakeRuntime) -> None:
    response = client.post("/api/practice", json=BASE, headers={"Origin": ORIGIN})
    assert response.json()["error"]["code"] == "idempotency_key_required"
    assert runtime.calls == []
