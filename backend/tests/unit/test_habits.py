from pathlib import Path

from app.config import load_config
from app.learning.habits import active_habits
from app.learning.mastery import PathEvent, suggest
from app.learning.progress import Completion
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import Event, load_event

FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures/events/library/event_fixture.yaml"
)
RULES = load_config(DEFAULT_CONFIG_DIR).app.learning.habits


def test_habits_use_recent_choices_and_each_event_previous_close() -> None:
    event = load_event(
        FIXTURE,
        topics={"topic_event_vs_price", "topic_exclusive_tip"},
        rejects=lambda _: False,
    )
    fall = event.model_dump()
    fall["prices"]["sessions"][0].update(close=20700, high=20700, ceiling=21000)
    fall["prices"]["sessions"][1].update(reference=20700, ceiling=21000)
    other = Event.model_validate(fall)
    events = {"rise": event, "fall": other}
    rows = [
        Completion("rise", "buy", 50),
        Completion("fall", "buy", 51),
        Completion("a", "allocate", 49.99),
        Completion("rise", "buy", 0),
        Completion("fall", "buy", 0),
        Completion("a", "allocate", 100),
    ]
    assert [(h.id, h.count) for h in active_habits(rows, events, RULES)] == [
        ("buy_after_rise", 2),
        ("buy_after_fall", 2),
        ("large_share", 2),
    ]
    assert active_habits(rows[:2], events, RULES) == []
    assert [
        h.id
        for h in active_habits([Completion("rise", "wait", 0), *rows], events, RULES)
    ] == ["buy_after_rise", "large_share"]


def test_suggestion_prefers_level_then_habit_then_topics_and_never_generates() -> None:
    candidates = [
        PathEvent("advanced", ("learn",), "advanced", ("large_share",)),
        PathEvent("covered", ("learn",), "basic"),
        PathEvent("tagged", ("other",), "basic", ("large_share",)),
    ]

    def pick(done: set[str], *, full: bool = False) -> tuple[str, str] | None:
        value = suggest(
            lessons=[],
            events=candidates,
            done=done,
            mastery={"learn": "learning"},
            last_answers={},
            current_order_level="full" if full else "simple",
            habits=["large_share"],
        )
        return None if value is None else (value.kind, value.id)

    assert pick(set()) == ("event", "tagged")
    assert pick(set(), full=True) == ("event", "advanced")
    # The level is a preference: an advanced event is still offered to a beginner.
    assert pick({"covered", "tagged"}) == ("event", "advanced")
    assert pick({"advanced", "covered", "tagged"}) == ("review", "learn")


def test_startup_rejects_an_unknown_event_habit(tmp_path: Path) -> None:
    import pytest
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.practice.scenarios import ContentError
    from app.settings import Settings

    (tmp_path / FIXTURE.name).write_text(
        FIXTURE.read_text().replace(
            "reviewed: true", "habits: [unknown]\nreviewed: true"
        )
    )
    app = create_app(
        event_dir=tmp_path, settings=Settings(db_path=tmp_path / "test.db")
    )
    with pytest.raises(ContentError, match="unknown habit tags"), TestClient(app):
        pass
