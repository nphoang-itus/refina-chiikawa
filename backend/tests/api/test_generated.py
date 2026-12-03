"""F11 acceptance with a fake Bedrock runtime and the real quota/storage code."""

import json
import logging
import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import closing
from itertools import count
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Config, load_config
from app.learning.generate import load_names, select_topic
from app.learning.mastery import Level, PathEvent, Suggestion, suggest
from app.main import DEFAULT_CONFIG_DIR, create_app
from app.providers.llm_bedrock import TOOL_NAME
from app.settings import BACKEND_DIR, Settings

ORIGIN = "https://refina.example"
ROUTE = "/api/generated-scenarios"
KEYS = count()


@pytest.fixture(autouse=True)
def generation_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """Runtime generation is retired by configuration (F11); its checks are kept."""

    def enabled(directory: Path) -> Config:
        config = load_config(directory)
        learning = config.app.learning
        scenario = learning.scenario.model_copy(update={"enabled": True})
        app = config.app.model_copy(
            update={"learning": learning.model_copy(update={"scenario": scenario})}
        )
        return config.model_copy(update={"app": app})

    monkeypatch.setattr("app.main.load_config", enabled)


class Runtime:
    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.break_field: str | None = None
        self.break_once = False

    def __call__(self, _timeout: float) -> "Runtime":
        return self

    def converse(self, **payload: Any) -> Mapping[str, object]:
        user = payload["messages"][0]["content"][0]["text"]
        self.prompts.append(user)
        broken = self.break_field
        if self.break_once:
            self.break_field = None
        company, group, people = (
            user.split("<names>\n", 1)[1].split("\n</names>", 1)[0].split("\n", 2)
        )
        company = company.removeprefix("Company: ")
        group = group.removeprefix("Group or channel: ")
        first, second = people.removeprefix("People: ").splitlines()
        model: dict[str, Any] = {
            "title": "Xem lại thông tin mới",
            "setup": [
                {
                    "kind": "message",
                    "author": group,
                    "text": f"{company} thông báo một kế hoạch.",
                },
                {
                    "kind": "post",
                    "author": first,
                    "text": f"{second} đặt câu hỏi về dữ kiện.",
                },
            ],
            "evidence": [
                {"title": "Thông báo", "text": "Nội dung chỉ mô tả kế hoạch."}
            ],
            "reasons": [
                {"id": f"r{i}", "text": "Tôi muốn xem lại thông tin."}
                for i in range(1, 4)
            ],
            "curated": {
                choice: {
                    "reflection": "Bạn chú ý đến dữ kiện hiện có.",
                    "question": "Điều gì còn thiếu?",
                }
                for choice in ("wait", "decline", "allocate")
            },
            "key_point_ids": ["k1", "k2"],
        }
        if broken == "author":
            model["setup"][0]["author"] = "Người ngoài"
        invalid_evidence = {
            "ticker": "Mã ABC",
            "url": "Xem https://example.com",
            "phone": "Gọi 090 123 4567",
            "email": "Gửi a@example.com",
            "issuer": "Thông báo của vinamilk",
            "event_issuer": "Báo cáo nhắc tới louis land.",
            "event_code": "Cổ phiếu bii được nhắc trong tin.",
            "name": "Bản tin của Công Ty Bịa Thêm",
        }
        if broken is not None and broken in invalid_evidence:
            model["evidence"][0]["text"] = invalid_evidence[broken]
        if broken == "market_terms":
            model["evidence"][0]["text"] = (
                "Cổ phiếu trên HNX và HOSE đặt lệnh ATO, ATC hoặc LO, giá tính bằng VND."
            )
        if broken == "key_point":
            model["key_point_ids"] = ["k1", "k1"]
        if broken == "advice":
            model["curated"]["wait"]["reflection"] = "Bạn nên mua."
        if broken == "question":
            model["curated"]["wait"]["question"] = "Hãy kiểm tra."
        if broken == "returns":
            model["returns"] = {"favourable": 99, "adverse": -99}
        return {
            "output": {
                "message": {
                    "content": [{"toolUse": {"name": TOOL_NAME, "input": model}}]
                }
            },
            "stopReason": "tool_use",
            "usage": {"inputTokens": 100, "outputTokens": 100},
        }


@pytest.fixture
def runtime() -> Runtime:
    return Runtime()


@pytest.fixture
def client(tmp_path: Path, runtime: Runtime) -> Iterator[TestClient]:
    app = create_app(
        settings=Settings(
            environment="production", public_origin=ORIGIN, db_path=tmp_path / "app.db"
        ),
        frontend_dir=tmp_path / "dist",
        bedrock_client=runtime,
    )
    with TestClient(app, base_url=ORIGIN) as client:
        assert client.get("/api/path").status_code == 200
        yield client


def post(
    client: TestClient, route: str, body: dict[str, Any], key: str | None = None
) -> Any:
    return client.post(
        route,
        json=body,
        headers={
            "Origin": ORIGIN,
            "Idempotency-Key": key
            if key is not None
            else f"generate-{next(KEYS):012d}",
        },
    )


FAILED_CHECK: dict[str, str | None] = {
    "author": "author",
    "ticker": "code_or_contact",
    "url": "code_or_contact",
    "phone": "code_or_contact",
    "email": "code_or_contact",
    "issuer": "real_name",
    "event_issuer": "real_name",
    "event_code": "real_name",
    "name": "unknown_name",
    "key_point": "key_points",
    "advice": "recommendation",
    # Rejected by the output schema before the checks: nothing to log.
    "question": None,
    "returns": None,
}


@pytest.mark.parametrize(
    "bad",
    [
        "author",
        "ticker",
        "url",
        "phone",
        "email",
        "issuer",
        "event_issuer",
        "event_code",
        "name",
        "key_point",
        "advice",
        "question",
        "returns",
    ],
)
def test_invalid_scenario_is_never_stored(
    client: TestClient,
    runtime: Runtime,
    tmp_path: Path,
    bad: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    runtime.break_field = bad
    with caplog.at_level(logging.INFO, logger="refina.requests"):
        result = post(client, ROUTE, {"ai_consent": True})
    failed = [
        r.getMessage() for r in caplog.records if "check_failed" in r.getMessage()
    ]
    if FAILED_CHECK[bad] is None:
        assert not failed
    else:
        assert [json.loads(m)["check_failed"] for m in failed] == [
            FAILED_CHECK[bad]
        ] * 2
    assert not any("Bạn nên mua" in r.getMessage() for r in caplog.records)
    assert result.status_code == 503, result.text
    assert result.json()["error"] == {
        "code": "generation_unavailable",
        "message_key": "generated.unavailable",
        "reason": "invalid_output",
        "fallback_topic_id": "topic_exclusive_tip",
    }
    with closing(sqlite3.connect(tmp_path / "app.db")) as db:
        assert db.execute("SELECT COUNT(*) FROM generated_scenarios").fetchone() == (0,)


def test_consent_kill_switch_and_scenario_quota(
    client: TestClient, runtime: Runtime, tmp_path: Path
) -> None:
    assert (
        post(client, ROUTE, {"ai_consent": False}).json()["error"]["code"]
        == "consent_required"
    )
    assert not runtime.prompts
    with closing(sqlite3.connect(tmp_path / "app.db")) as db, db:
        db.execute("INSERT INTO meta (key, value) VALUES ('kill_switch', 'on')")
    stopped = post(client, ROUTE, {"ai_consent": True})
    assert stopped.status_code == 503
    assert stopped.json()["error"]["reason"] == "kill_switch"
    assert not runtime.prompts
    with closing(sqlite3.connect(tmp_path / "app.db")) as db, db:
        db.execute("UPDATE meta SET value = 'off' WHERE key = 'kill_switch'")
    cap = load_config(DEFAULT_CONFIG_DIR).app.quotas.scenarios_per_subject
    for _ in range(cap):
        assert post(client, ROUTE, {"ai_consent": True}).status_code == 201
    last = post(client, ROUTE, {"ai_consent": True})
    assert last.status_code == 503
    assert last.json()["error"]["reason"] == "quota"
    assert len(runtime.prompts) == cap


def test_owned_generated_scenario_replays_and_can_be_practised(
    client: TestClient, runtime: Runtime, tmp_path: Path
) -> None:
    with closing(sqlite3.connect(tmp_path / "app.db")) as db, db:
        session = db.execute("SELECT id FROM sessions").fetchone()[0]
        db.execute(
            "INSERT INTO completions (session_id, scenario_id, choice, allocation_pct, reason_text, created_at) "
            "VALUES (?, 'scenario_b', 'allocate', 60, 'PRIVATE_REASON_SENTINEL', '2026-01-01')",
            (session,),
        )
    key = "scenario-replay-key"
    first = post(client, ROUTE, {"ai_consent": True}, key)
    assert first.status_code == 201, first.text
    scenario = first.json()
    assert post(client, ROUTE, {"ai_consent": True}, key).json() == scenario
    assert len(runtime.prompts) == 1
    assert "PRIVATE_REASON_SENTINEL" not in runtime.prompts[0]
    assert "Vietcombank" not in runtime.prompts[0]
    names = load_names(BACKEND_DIR / "content/fictional_names.yaml", [])
    assert any(company in runtime.prompts[0] for company in names.companies)
    assert len([name for name in names.people if name in runtime.prompts[0]]) == 2
    assert scenario["generated"] is True
    assert scenario["label"] == "generated.label"
    assert scenario["evidence"][0]["label"] == "generated.evidence_label"
    defaults = load_config(DEFAULT_CONFIG_DIR).app.learning.scenario.returns
    assert scenario["returns"] == {
        "favourable_bp": defaults.favourable_bp,
        "adverse_bp": defaults.adverse_bp,
    }
    assert "curated" not in scenario
    scenario_id = scenario["id"]
    assert client.get(f"{ROUTE}/{scenario_id}").json() == scenario

    body = {
        "scenario_id": scenario_id,
        "choice": "allocate",
        "virtual_budget_vnd": 2000000,
        "allocation_vnd": 500000,
        "reason": {"preset_id": "r1"},
    }
    practice = post(client, "/api/practice", body)
    assert practice.status_code == 200, practice.text
    assert practice.json()["reflection_mode"] == "curated"
    lesson = post(client, "/api/lessons", body).json()
    assert lesson["lesson_mode"] == "authored"
    question = lesson["questions"][0]
    quiz = post(
        client,
        "/api/quiz-answers",
        {
            "lesson_id": lesson["lesson_id"],
            "answers": [
                {
                    "question_id": question["id"],
                    "option_id": question["options"][0]["id"],
                }
            ],
        },
    ).json()
    assert quiz["mastery"] == {scenario["topic"]: "learning"}
    path = client.get("/api/path").json()
    assert any(
        item["id"] == scenario_id and item["state"] == "done"
        for item in path["generated"]
    )

    client.cookies.clear()
    client.get("/api/path")
    assert client.get(f"{ROUTE}/{scenario_id}").status_code == 404
    assert post(client, "/api/practice", body).status_code == 404
    assert post(client, "/api/lessons", body).status_code == 404


def test_market_terms_are_not_ticker_like_codes(
    client: TestClient, runtime: Runtime
) -> None:
    runtime.break_field = "market_terms"
    result = post(client, ROUTE, {"ai_consent": True})
    assert result.status_code == 201, result.text


def test_generation_uses_only_topics_of_authored_lessons() -> None:
    mastery: dict[str, Level] = {"lesson": "learning", "order": "learning"}
    latest = {"order": "1", "lesson": "2"}
    allowed = {"lesson"}
    assert select_topic("order", mastery, latest, "lesson", allowed) == "lesson"
    assert select_topic(None, {"order": "learning"}, latest, "x", allowed) == "x"


def test_topic_selection_prefers_requested_learning_then_oldest_answer() -> None:
    mastery: dict[str, Level] = {
        "a": "new",
        "b": "understood",
        "c": "learning",
        "d": "learning",
    }
    latest = {"b": "1", "c": "3", "d": "2"}
    assert select_topic("c", mastery, latest, "a") == "c"
    assert select_topic("b", mastery, latest, "a") == "d"
    assert (
        select_topic("unrecognised", {"a": "new", "b": "understood"}, latest, "a")
        == "b"
    )
    assert select_topic(None, {"a": "new"}, {}, "a") == "a"


def test_last_resort_may_suggest_an_advanced_event_at_simple_level() -> None:
    assert suggest(
        lessons=[],
        events=[PathEvent("advanced", ("topic",), "advanced")],
        done=set(),
        mastery={"topic": "new"},
        last_answers={},
        current_order_level="simple",
    ) == Suggestion("event", "advanced")


def test_worst_case_scenario_prompt_fits_the_input_limit() -> None:
    """The longest topic, habit note and names must pass the pre-dispatch size check."""
    import yaml  # type: ignore[import-untyped]

    from app.guardrails.recommendation_filter import RecommendationFilter
    from app.learning.generate import ScenarioOutput
    from app.learning.habits import load_habits
    from app.learning.topics import load_topics
    from app.prompts import load_prompt
    from app.providers.llm_bedrock import converse_payload, converse_size

    config = load_config(DEFAULT_CONFIG_DIR)
    content = BACKEND_DIR / "content"
    rf = RecommendationFilter(config.filter)
    topics = load_topics(content / "topics", config.app.learning)
    habits = load_habits(content / "habits", rf.rejects)
    pool = load_names(content / "fictional_names.yaml", [])
    prompt = load_prompt("scenario", version=2)

    def longest(values: list[str]) -> str:
        return max(values, key=lambda value: len(value.encode()))

    people = sorted(pool.people, key=lambda value: len(value.encode()))[-2:]
    authored = {
        yaml.safe_load(path.read_text(encoding="utf-8"))["topic"]
        for path in (content / "scenarios").glob("*.yaml")
    }
    worst = 0
    # F11: only topics of the authored lessons are ever generated.
    for topic in (topics[topic_id] for topic_id in sorted(authored)):
        user = prompt.render(
            topic_title=topic.title,
            key_points="\n".join(f"{k.id}: {k.text}" for k in topic.key_points),
            key_point_ids=", ".join(k.id for k in topic.key_points),
            banned_phrases="\n".join(rf.phrases),
            habit_note=longest(["\n".join(h.points) for h in habits.values()]),
            company=longest(pool.companies),
            group=longest(pool.groups),
            people="\n".join(people),
            authors="\n".join([longest(pool.groups), *people]),
            level="advanced",
            limits=config.app.learning.scenario.prompt_limits(),
        )
        payload = converse_payload(
            config.providers.llm, "scenario", prompt.system, user, ScenarioOutput
        )
        worst = max(worst, converse_size(payload))
    assert worst <= config.providers.llm.tasks.scenario.max_input_tokens


def test_a_failed_check_gets_one_new_attempt_and_one_quota_charge(
    client: TestClient, runtime: Runtime, tmp_path: Path
) -> None:
    runtime.break_field = "advice"
    runtime.break_once = True
    result = post(client, ROUTE, {"ai_consent": True})
    assert result.status_code == 201, result.text
    assert len(runtime.prompts) == 2
    with closing(sqlite3.connect(tmp_path / "app.db")) as db:
        assert db.execute(
            "SELECT COUNT(*) FROM quota_charges WHERE kind = 'scenario'"
        ).fetchone() == (1,)


def test_names_with_straight_quotes_are_restored() -> None:
    from app.learning.generate import ScenarioOutput, restore_names

    name = "Nhóm “Cà Phê Sáng”"
    output = ScenarioOutput.model_validate(
        {
            "title": "Tin mới",
            "setup": [
                {"kind": "message", "author": 'Nhóm "Cà Phê Sáng"', "text": "Chào."}
            ],
            "evidence": [],
            "reasons": [{"id": f"r{i}", "text": "Tôi thấy tin."} for i in (1, 2, 3)],
            "curated": {
                choice: {"reflection": 'Tin từ Nhóm "Cà Phê Sáng".', "question": "Ai?"}
                for choice in ("wait", "decline", "allocate")
            },
            "key_point_ids": ["k1", "k2"],
        }
    )
    restored = restore_names(output, ["Công ty A", name, "An", "Bình"])
    assert restored.setup[0].author == name
    assert restored.curated.wait.reflection == f"Tin từ {name}."


def test_runtime_generation_is_off_as_shipped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main.load_config", load_config)
    runtime = Runtime()
    app = create_app(
        settings=Settings(db_path=tmp_path / "off.db", public_origin=ORIGIN),
        bedrock_client=runtime,
    )
    with TestClient(app, base_url=ORIGIN) as client:
        assert client.get("/api/path").json()["practice_next"]
        response = client.post(
            ROUTE,
            json={"ai_consent": True},
            headers={"Origin": ORIGIN, "Idempotency-Key": "retired-generation-key"},
        )
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "generation_unavailable"
    assert runtime.prompts == []
