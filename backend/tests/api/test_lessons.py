"""F9 acceptance tests: lessons with a fake Bedrock runtime, quiz, mastery, path."""

import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.lesson import LessonInput, LessonOutput, check_lesson
from app.learning.mastery import Level, PathEvent, level, order_level, suggest
from app.learning.progress import Answer
from app.learning.quiz import choose
from app.learning.topics import check_topics, load_topics
from app.main import (
    DEFAULT_CONFIG_DIR,
    DEFAULT_SCENARIO_DIR,
    DEFAULT_TOPIC_DIR,
    create_app,
)
from app.practice.scenarios import ContentError, load_scenarios
from app.prompts import load_prompt
from app.providers.llm_bedrock import TOOL_NAME
from app.settings import Settings

ORIGIN = "https://refina.example"


class FakeRuntime:
    """Stands in for the Bedrock runtime client; returns queued tool inputs."""

    def __init__(self) -> None:
        self.outputs: list[Mapping[str, object]] = []
        self.calls: list[dict[str, object]] = []

    def __call__(self, _timeout: float) -> "FakeRuntime":
        return self

    def converse(self, **payload: object) -> Mapping[str, object]:
        self.calls.append(payload)
        output = self.outputs.pop(0) if self.outputs else lesson_output()
        return {
            "output": {
                "message": {
                    "content": [{"toolUse": {"name": TOOL_NAME, "input": output}}]
                }
            },
            "stopReason": "tool_use",
            "usage": {"inputTokens": 100, "outputTokens": 50},
        }


CONFIG = load_config(DEFAULT_CONFIG_DIR)
LEARNING = CONFIG.app.learning
REASON = "Nhóm nói chỉ vài người biết tin này"
BASE: dict[str, Any] = {
    "scenario_id": "scenario_a",
    "choice": "allocate",
    "virtual_budget_vnd": 2_000_000,
    "allocation_vnd": 500_000,
    "reason": {"preset_id": "r1", "text": None},
    "ai_consent": True,
}


def lesson_output(**changes: Any) -> dict[str, Any]:
    output: dict[str, Any] = {
        "sections": [
            {
                "heading": "Tin trong nhóm chưa phải tin công bố",
                "body": "Tin về thương vụ chỉ có trong nhóm chat của Gió Nồm Invest.",
                "key_point_ids": ["k1"],
            },
            {
                "heading": "Kiểm tra trang công bố",
                "body": "Trang công bố của Thủy sản Bến Lạch chưa nhắc tới thương vụ.",
                "key_point_ids": ["k2"],
            },
        ],
        "personal": {
            "span": "chỉ vài người biết",
            "text": "Lý do của bạn dựa vào việc tin chỉ có trong nhóm.",
        },
    }
    output.update(changes)
    return output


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
        event_dir=Path(__file__).resolve().parents[1]
        / "fixtures"
        / "events"
        / "library",
    )
    with TestClient(app, base_url=ORIGIN) as test_client:
        assert test_client.get("/api/scenarios").status_code == 200
        yield test_client


EVENT_BODY: dict[str, Any] = {
    "scenario_id": "event_fixture",
    "choice": "buy",
    "virtual_budget_vnd": 50_000_000,
    "order": {"shares": 300, "buy": {"type": "ATO"}},
    "reason": {"preset_id": "r1"},
    "ai_consent": True,
}


KEYS = iter(f"lesson-key-{n:06d}" for n in range(1_000_000))


def post(client: TestClient, path: str, body: dict[str, Any]) -> Any:
    return client.post(
        path, json=body, headers={"Origin": ORIGIN, "Idempotency-Key": next(KEYS)}
    )


def lesson(
    client: TestClient, runtime: FakeRuntime, output: Any = None, **body: Any
) -> dict[str, Any]:
    runtime.outputs.append(lesson_output() if output is None else output)
    response = post(client, "/api/lessons", {**BASE, **body})
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return data


# Content


def test_topic_content_checks_pass() -> None:
    topics = load_topics(DEFAULT_TOPIC_DIR, LEARNING)
    scenarios = load_scenarios(DEFAULT_SCENARIO_DIR)
    check_topics(topics, scenarios, RecommendationFilter(CONFIG.filter).rejects)
    for topic in topics.values():
        assert len(topic.questions) >= LEARNING.min_questions_per_topic


def test_unknown_scenario_topic_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "topic_other.yaml").write_text(
        (DEFAULT_TOPIC_DIR / "topic_exclusive_tip.yaml")
        .read_text(encoding="utf-8")
        .replace("id: topic_exclusive_tip", "id: topic_other"),
        encoding="utf-8",
    )
    topics = load_topics(tmp_path, LEARNING)
    with pytest.raises(ContentError, match="unknown topic"):
        check_topics(topics, load_scenarios(DEFAULT_SCENARIO_DIR), lambda _: False)


# Lesson


def test_valid_ai_lesson(client: TestClient, runtime: FakeRuntime) -> None:
    data = lesson(client, runtime)
    assert (data["lesson_mode"], data["fallback_reason"]) == ("ai", None)
    assert data["personal"]["span"] == "chỉ vài người biết"
    assert len(data["questions"]) == LEARNING.quiz_questions
    for question in data["questions"]:
        for option in question["options"]:
            assert set(option) == {"id", "text"}


@pytest.mark.parametrize(
    "output",
    [
        lesson_output(
            sections=[
                {**lesson_output()["sections"][0], "key_point_ids": ["k9"]},
                lesson_output()["sections"][1],
            ]
        ),
        lesson_output(
            sections=[
                lesson_output()["sections"][0],
                {**lesson_output()["sections"][1], "key_point_ids": ["k1"]},
            ]
        ),
        lesson_output(personal={"span": "không có trong lý do", "text": "x"}),
        lesson_output(
            sections=[
                {**lesson_output()["sections"][0], "body": "Bạn nên mua thêm."},
                lesson_output()["sections"][1],
            ]
        ),
        lesson_output(
            sections=[
                {**lesson_output()["sections"][0], "body": "Giống như cổ phiếu HPG."},
                lesson_output()["sections"][1],
            ]
        ),
        lesson_output(sections=lesson_output()["sections"][:1]),
        lesson_output(
            sections=[
                {
                    **lesson_output()["sections"][0],
                    "body": "Giống chuyện của Công ty Sao Mai năm trước.",
                },
                lesson_output()["sections"][1],
            ]
        ),
    ],
    ids=[
        "unknown_key_point",
        "one_key_point",
        "span",
        "advice",
        "ticker",
        "one_section",
        "company",
    ],
)
def test_bad_lesson_output_is_authored(
    client: TestClient, runtime: FakeRuntime, output: dict[str, Any]
) -> None:
    data = lesson(client, runtime, output)
    assert (data["lesson_mode"], data["fallback_reason"]) == (
        "authored",
        "invalid_output",
    )
    assert data["personal"] is None


def test_personal_without_reason_is_invalid(
    client: TestClient, runtime: FakeRuntime
) -> None:
    data = lesson(client, runtime, reason=None)
    assert data["fallback_reason"] == "invalid_output"


def test_no_consent_makes_no_call(client: TestClient, runtime: FakeRuntime) -> None:
    response = post(client, "/api/lessons", {**BASE, "ai_consent": False})
    data = response.json()
    assert (data["lesson_mode"], data["fallback_reason"]) == ("authored", "no_consent")
    assert runtime.calls == []


def test_kill_switch_and_quota_are_ai_unavailable(
    client: TestClient, runtime: FakeRuntime, tmp_path: Path
) -> None:
    for _ in range(CONFIG.app.quotas.lessons_per_subject):
        assert lesson(client, runtime)["lesson_mode"] == "ai"
    data = lesson(client, runtime)
    assert data["fallback_reason"] == "ai_unavailable"
    with closing(sqlite3.connect(tmp_path / "t.db")) as db:
        db.execute("INSERT INTO meta (key, value) VALUES ('kill_switch', 'on')")
        db.commit()
    calls = len(runtime.calls)
    data = lesson(client, runtime)
    assert data["fallback_reason"] == "ai_unavailable"
    assert len(runtime.calls) == calls


def test_saved_lesson_shows_the_same_text(
    client: TestClient, runtime: FakeRuntime
) -> None:
    data = lesson(client, runtime)
    saved = client.get(f"/api/lessons/{data['lesson_id']}").json()
    assert saved["sections"] == data["sections"]
    assert saved["personal"] == {"span": None, "text": data["personal"]["text"]}
    assert saved["questions"] == data["questions"]
    listing = client.get("/api/lessons").json()["lessons"]
    assert [item["id"] for item in listing] == [data["lesson_id"]]


def test_lesson_of_another_session_is_404(
    client: TestClient, runtime: FakeRuntime
) -> None:
    data = lesson(client, runtime)
    client.cookies.clear()
    client.get("/api/scenarios")
    assert client.get(f"/api/lessons/{data['lesson_id']}").status_code == 404


def test_guest_reasons_are_never_stored(
    client: TestClient, runtime: FakeRuntime, tmp_path: Path
) -> None:
    lesson(client, runtime, reason={"preset_id": None, "text": "Lý do riêng của tôi"})
    with closing(sqlite3.connect(tmp_path / "t.db")) as db:
        rows = db.execute(
            "SELECT reason_preset, reason_text FROM completions"
        ).fetchall()
        assert rows == [(None, None)]
        raw = db.execute("SELECT lesson_json FROM lessons").fetchone()[0]
    assert "chỉ vài người biết" not in raw


# Quiz


def test_grading_and_already_answered(client: TestClient, runtime: FakeRuntime) -> None:
    data = lesson(client, runtime)
    question = data["questions"][0]
    topic_id, _, local = question["id"].partition(":")
    topics = load_topics(DEFAULT_TOPIC_DIR, LEARNING)
    right = topics[topic_id].question(local).correct_option  # type: ignore[union-attr]
    response = post(
        client,
        "/api/quiz-answers",
        {
            "lesson_id": data["lesson_id"],
            "answers": [{"question_id": question["id"], "option_id": right.id}],
        },
    )
    body = response.json()
    assert body["results"][0]["correct"] is True
    assert body["results"][0]["correct_explanation"] == right.explanation
    assert body["mastery"] == {topic_id: "learning"}
    again = post(
        client,
        "/api/quiz-answers",
        {
            "lesson_id": data["lesson_id"],
            "answers": [{"question_id": question["id"], "option_id": right.id}],
        },
    )
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "already_answered"


def test_answer_outside_the_lesson_is_rejected(
    client: TestClient, runtime: FakeRuntime
) -> None:
    data = lesson(client, runtime)
    response = post(
        client,
        "/api/quiz-answers",
        {
            "lesson_id": data["lesson_id"],
            "answers": [{"question_id": "topic_exclusive_tip:q99", "option_id": "a"}],
        },
    )
    assert response.status_code == 422


# Mastery and suggestion


@pytest.mark.parametrize(
    ("results", "expected"),
    [
        ([], "new"),
        ([False], "learning"),
        ([True, False], "learning"),
        ([True, True], "understood"),
        ([True, False, True], "understood"),
        ([True, True, False, False], "learning"),
    ],
)
def test_mastery_levels(results: list[bool], expected: str) -> None:
    assert level(results, LEARNING) == expected


EVENTS = [
    PathEvent("event_1", ("topic_a",), "advanced"),
    PathEvent("event_2", ("topic_a", "topic_b"), "advanced"),
    PathEvent("event_3", ("topic_a", "topic_b"), "basic"),
]


def test_suggestion_rules() -> None:
    lessons = ["scenario_a", "scenario_b"]
    first = suggest(
        lessons=lessons, events=EVENTS, done=set(), mastery={}, last_answers={}
    )
    assert first is not None and (first.kind, first.id) == ("lesson", "scenario_a")
    done = set(lessons)
    mastery: Any = {"topic_a": "learning", "topic_b": "learning"}
    second = suggest(
        lessons=lessons, events=EVENTS, done=done, mastery=mastery, last_answers={}
    )
    assert second is not None and second.id == "event_3"  # most topics, then basic
    third = suggest(
        lessons=lessons,
        events=EVENTS,
        done=done | {"event_1", "event_2", "event_3"},
        mastery=mastery,
        last_answers={"topic_a": "2", "topic_b": "1"},
    )
    assert third is not None and (third.kind, third.id) == ("review", "topic_b")
    fourth = suggest(
        lessons=lessons,
        events=EVENTS,
        done=done,
        mastery={"topic_a": "understood"},
        last_answers={},
    )
    assert fourth is not None and (fourth.kind, fourth.id) == ("event", "event_1")
    assert (
        suggest(
            lessons=lessons,
            events=EVENTS,
            done=done | {e.id for e in EVENTS},
            mastery={},
            last_answers={},
        )
        is None
    )


def test_quiz_prefers_unanswered_and_adds_weakest_topic() -> None:
    topics = load_topics(DEFAULT_TOPIC_DIR, LEARNING)
    own = topics["topic_exclusive_tip"]
    history = [
        Answer("topic_exclusive_tip", "q1", True, "1"),
        Answer("topic_event_vs_price", "q1", False, "2"),
    ]
    mastery: Any = {
        "topic_exclusive_tip": "learning",
        "topic_event_vs_price": "learning",
    }
    chosen = choose(own, topics, history, mastery, LEARNING)
    assert [(t.id, q.id) for t, q in chosen] == [
        ("topic_exclusive_tip", "q2"),
        ("topic_exclusive_tip", "q3"),
        ("topic_event_vs_price", "q2"),
    ]


def test_path_follows_progress(client: TestClient, runtime: FakeRuntime) -> None:
    path = client.get("/api/path").json()
    assert path["suggestion"] == {"kind": "lesson", "id": "scenario_a"}
    assert {t["mastery"] for t in path["topics"]} == {"new"}
    lesson(client, runtime)
    path = client.get("/api/path").json()
    assert path["lessons"][0]["state"] == "done"
    assert path["suggestion"] == {"kind": "lesson", "id": "scenario_b"}


def test_event_api_and_progress(client: TestClient) -> None:
    event_id = "event_fixture"
    headers = client.get("/api/events").json()
    assert headers == [
        {
            "id": event_id,
            "title": "Fixture report exercise",
            "level": "basic",
            "topics": ["topic_event_vs_price", "topic_exclusive_tip"],
            "company": {"name": "Fixture Harbor", "ticker": "ZZX", "exchange": "HNX"},
            "decision_date": "2024-01-03",
            "state": "new",
        }
    ]
    assert client.get("/api/path").json()["events"] == headers
    detail = client.get(f"/api/events/{event_id}").json()
    assert {"curated", "checks", "reviewed"}.isdisjoint(detail)
    assert "checks" not in detail["prices"]
    assert detail["budget"] == {
        "presets_vnd": [20000000, 50000000, 100000000],
        "default_vnd": 50000000,
        "min_vnd": 10000000,
        "max_vnd": 1000000000,
    }
    assert detail["prices"]["sessions"][2]["open"] == 20100
    assert detail["rules"]["lot"] == 100
    concepts = {c["id"]: c for c in detail["concepts"]}
    assert concepts["fees_tax"]["topic_id"] == "topic_fees_tax_settlement"
    check = concepts["lot_and_tick"]["check"]
    assert sum(option["correct"] for option in check["options"]) == 1
    assert all(option["explanation"] for option in check["options"])
    assert all(source["url"].startswith("https:") for source in detail["sources"])
    assert client.get("/api/events/event_unknown").status_code == 404

    body = {**EVENT_BODY, "ai_consent": False}
    expected = {
        "historical": {
            "buy": {"filled": True, "date": "2024-01-04", "price_vnd": 20100},
            "sell": {
                "filled": False,
                "date": None,
                "price_vnd": None,
                "estimate": {"date": "2024-01-09", "price_vnd": 20500},
            },
            "buy_fee": 9045,
            "sell_fee": 9225,
            "sell_tax": 6150,
            "cash_end": 50095580,
            "profit": 95580,
            "profit_pct": 1.6,
            "index_change_pct": -1.0,
        }
    }
    practice = post(client, "/api/practice", body)
    assert practice.status_code == 200, practice.text
    assert practice.json()["consequences"] == expected
    assert practice.json()["reflection_mode"] == "curated"
    assert client.get("/api/events").json()[0]["state"] == "new"
    for choice in ("wait", "decline"):
        skipped = post(
            client, "/api/practice", {**body, "choice": choice, "order": None}
        )
        historical = skipped.json()["consequences"]["historical"]
        assert historical["buy"] is None
        assert historical["sell"] is None
        assert historical["cash_end"] == 50000000
        assert historical["profit"] == 0

    for scenario in client.get("/api/path").json()["lessons"]:
        result = post(
            client,
            "/api/lessons",
            {
                **BASE,
                "scenario_id": scenario["id"],
                "reason": None,
                "ai_consent": False,
            },
        )
        assert result.status_code == 200, result.text
    assert client.get("/api/path").json()["suggestion"] == {
        "kind": "event",
        "id": event_id,
    }

    lesson = post(client, "/api/lessons", body)
    assert lesson.status_code == 200, lesson.text
    assert lesson.json()["consequences"] == expected
    assert lesson.json()["topic_id"] == "topic_event_vs_price"
    assert client.get("/api/events").json()[0]["state"] == "done"
    assert client.get("/api/path").json()["events"][0]["state"] == "done"
    assert any(
        item["title"] == headers[0]["title"]
        for item in client.get("/api/lessons").json()["lessons"]
    )
    client.cookies.clear()
    assert client.get("/api/events").json()[0]["state"] == "new"


@pytest.mark.parametrize(
    ("body", "mode"),
    [
        ("ZZX công bố kế hoạch.", "ai"),
        ("Sở Giao dịch Chứng khoán đã công bố lịch giao dịch.", "ai"),
        ("Trung tâm Lưu ký cập nhật thông tin.", "ai"),
        ("Giá đóng cửa trên HNX được ghi nhận.", "ai"),
        ("Từ HNX, thông tin được cập nhật theo phiên.", "ai"),
        ("Bảng giá trên HOSE và UPCOM dùng làm bối cảnh.", "ai"),
        ("ZZY công bố kế hoạch.", "authored"),
        ("Another Company công bố kế hoạch.", "authored"),
        ("Công ty Vịnh Xanh công bố kế hoạch.", "authored"),
    ],
)
def test_event_lesson_restricts_entities(
    client: TestClient, runtime: FakeRuntime, body: str, mode: str
) -> None:
    runtime.outputs.append(
        {
            "sections": [
                {"heading": "Dữ kiện", "body": body, "key_point_ids": ["k1"]},
                {
                    "heading": "Bối cảnh",
                    "body": "Đọc thông tin đã công bố.",
                    "key_point_ids": ["k2"],
                },
            ]
        }
    )
    response = post(
        client,
        "/api/lessons",
        {
            **EVENT_BODY,
            "reason": {"text": "Another Company (ZZY) cũng từng công bố."},
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["lesson_mode"] == mode
    assert response.json()["fallback_reason"] == (
        "invalid_output" if mode == "authored" else None
    )
    prompt = str(runtime.calls[-1]["messages"])
    assert "Fixture Harbor (ZZX)" in prompt
    assert "Doanh nghiệp công bố kế hoạch mới." in prompt
    assert "Doanh nghiệp công bố tiến độ sau đó." in prompt
    assert "20500" not in prompt


@pytest.mark.parametrize(
    ("text", "valid"),
    [
        ("Trung tâm Dữ liệu giải thích cách đọc số liệu.", True),
        ("ZZY cũng được ghi nhận trong bảng.", False),
    ],
)
def test_event_lesson_allows_names_from_key_points_but_not_other_tickers(
    text: str, valid: bool
) -> None:
    topic = load_topics(DEFAULT_TOPIC_DIR, LEARNING)["topic_event_vs_price"]
    topic.key_points[0] = topic.key_points[0].model_copy(
        update={"text": "Trung tâm Dữ liệu giải thích cách đọc số liệu."}
    )
    data = LessonInput(
        title="Fixture",
        summary="Fixture Harbor (ZZX)",
        choice="wait",
        allocation_pct=Decimal(0),
        reason=None,
        mastery="new",
        context=["Trong bảng có các mã ZZX và ZZY."],
        event_company=("Fixture Harbor", "ZZX"),
    )
    output = LessonOutput.model_validate(
        {
            "sections": [
                {"heading": "Dữ kiện", "body": text, "key_point_ids": ["k1"]},
                {
                    "heading": "Bối cảnh",
                    "body": "Đọc thông tin đã công bố.",
                    "key_point_ids": ["k2"],
                },
            ]
        }
    )
    checked = check_lesson(
        output, topic, data, RecommendationFilter(CONFIG.filter), LEARNING.lesson
    )
    assert (checked is not None) == valid


def test_event_reflection_uses_v2_and_only_predecision_context(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs.append(
        {
            "span": "kế hoạch",
            "reflection": "Bạn dựa vào bản công bố.",
            "question": "Bạn còn thiếu thông tin gì?",
        }
    )
    response = post(client, "/api/practice", EVENT_BODY)
    assert response.status_code == 200, response.text
    assert response.json()["reflection_mode"] == "ai"
    prompt = str(runtime.calls[-1]["messages"])
    assert "Doanh nghiệp công bố kế hoạch mới." in prompt
    assert "Doanh nghiệp công bố tiến độ sau đó." not in prompt
    assert "20500" not in prompt
    assert runtime.calls[-1]["system"] == [
        {"text": load_prompt("reflect", version=2).system}
    ]


def test_fictional_reflection_still_uses_v1(
    client: TestClient, runtime: FakeRuntime
) -> None:
    runtime.outputs.append(
        {
            "span": "chỉ vài người biết",
            "reflection": "Bạn dựa vào thông tin trong nhóm.",
            "question": "Bạn còn thiếu thông tin gì?",
        }
    )
    response = post(client, "/api/practice", {**BASE, "reason": {"text": REASON}})
    assert response.status_code == 200, response.text
    assert response.json()["reflection_mode"] == "ai"
    assert runtime.calls[-1]["system"] == [{"text": load_prompt("reflect").system}]


@pytest.mark.parametrize("endpoint", ["/api/practice", "/api/lessons"])
@pytest.mark.parametrize(
    ("order", "code"),
    [
        ({"shares": 101, "buy": {"type": "ATO"}}, "invalid_lot"),
        ({"shares": True, "buy": {"type": "ATO"}}, "invalid_lot"),
        ({"shares": 100, "buy": {"type": "LO", "price_vnd": 21500}}, "invalid_price"),
        ({"shares": 100, "buy": {"type": "LO", "price_vnd": 20110}}, "invalid_price"),
        ({"shares": 100, "buy": {"type": "LO"}}, "invalid_price"),
        ({"shares": 100, "buy": {"type": "ATO", "price_vnd": 20100}}, "invalid_price"),
        ({"shares": 2400, "buy": {"type": "ATO"}}, "insufficient_cash"),
        (
            {
                "shares": 100,
                "buy": {"type": "ATO"},
                "sell": {"type": "ATC", "date": "2024-01-05"},
            },
            "invalid_sell_date",
        ),
        (
            {
                "shares": 100,
                "buy": {"type": "ATO"},
                "sell": {"type": "ATC", "date": "unknown"},
            },
            "invalid_sell_date",
        ),
        (
            {
                "shares": 100,
                "buy": {"type": "ATO"},
                "sell": {"type": "LO", "date": "2024-01-08", "price_vnd": 21900},
            },
            "invalid_price",
        ),
    ],
)
def test_event_order_validation(
    client: TestClient, endpoint: str, order: dict[str, object], code: str
) -> None:
    response = post(client, endpoint, {**EVENT_BODY, "order": order})
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == code


def test_order_level_follows_configured_mastery(client: TestClient) -> None:
    assert client.get("/api/path").json()["order_level"] == "simple"
    config = LEARNING.order_levels
    understood: dict[str, Level] = dict.fromkeys(config.limit, "understood")
    assert order_level(understood, config) == "limit"
    understood.update(dict.fromkeys(config.full, "understood"))
    assert order_level(understood, config) == "full"


def test_active_habit_is_sent_checked_and_persisted_in_lesson(
    client: TestClient, runtime: FakeRuntime
) -> None:
    claim = {
        **BASE,
        "virtual_budget_vnd": 2_000_000,
        "allocation_vnd": 1_000_000,
        "ai_consent": False,
    }
    for _ in range(3):
        assert post(client, "/api/lessons", claim).status_code == 200
    assert client.get("/api/path").json()["habits"] == [
        {"id": "large_share", "count": 3, "last": 3, "window": None}
    ]

    habit = {"habit_id": "large_share", "text": "Bạn có thể xem lại tỷ trọng đã chọn."}
    result = lesson(client, runtime, lesson_output(habit=habit))
    assert result["habit"] == habit
    assert client.get(f"/api/lessons/{result['lesson_id']}").json()["habit"] == habit
    assert "large_share" in str(runtime.calls[-1]["messages"])

    wrong = lesson(
        client,
        runtime,
        lesson_output(
            habit={"habit_id": "buy_after_rise", "text": "Xem lại lựa chọn."}
        ),
    )
    assert (wrong["habit"], wrong["fallback_reason"]) == (None, "invalid_output")


def test_no_active_habit_rejects_a_habit_in_model_output(
    client: TestClient, runtime: FakeRuntime
) -> None:
    result = lesson(
        client,
        runtime,
        lesson_output(habit={"habit_id": "large_share", "text": "Xem lại lựa chọn."}),
    )
    assert (result["habit"], result["fallback_reason"]) == (None, "invalid_output")


@pytest.mark.parametrize("partial", [False, True], ids=["reason", "cited_span"])
def test_habit_cannot_store_a_guest_reason(
    client: TestClient, runtime: FakeRuntime, partial: bool
) -> None:
    for _ in range(3):
        assert (
            post(
                client,
                "/api/lessons",
                {**BASE, "allocation_vnd": 1_000_000, "ai_consent": False},
            ).status_code
            == 200
        )

    reason = "Tôi đã nghe một chi tiết riêng tư hôm qua."
    span = "chi tiết riêng tư"
    quote = span if partial else reason
    result = lesson(
        client,
        runtime,
        lesson_output(
            personal={"span": span, "text": "Bạn dựa vào thông tin nghe được."},
            habit={"habit_id": "large_share", "text": f"Bạn đã viết: {quote}"},
        ),
        reason={"text": reason},
    )
    assert (result["habit"], result["fallback_reason"]) == (None, "invalid_output")
    saved = client.get(f"/api/lessons/{result['lesson_id']}")
    assert saved.status_code == 200
    assert saved.json()["habit"] is None
    assert quote not in saved.text
