from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import load_event, load_events
from app.practice.scenarios import ContentError

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events" / "library"
TOPICS = {"topic_event_vs_price", "topic_exclusive_tip"}
REJECTS = RecommendationFilter(load_config(DEFAULT_CONFIG_DIR).filter).rejects


def test_event_keeps_only_predecision_sessions_for_before_view() -> None:
    event = load_event(FIXTURES / "event_fixture.yaml", topics=TOPICS, rejects=REJECTS)
    assert [session.close for session in event.before_sessions] == [19000, 20000]
    assert event.before_sessions[-1].date == event.decision_date


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["context"][0].update(sources=[]), "at least 1 item"),
        (lambda d: d["outcome"][0].update(sources=["s9"]), "unknown sources"),
        (lambda d: d["context"][0].update(sources=["s2"]), "hindsight"),
        (lambda d: d["prices"]["sessions"].pop(0), "cover the window"),
        (lambda d: d["prices"]["sessions"].reverse(), "ascending order"),
        (
            lambda d: d["prices"]["sessions"][1].update(close=99999),
            "outside their band",
        ),
        (
            lambda d: d["prices"]["sessions"][1].update(reference=19500),
            "reference differs",
        ),
        (lambda d: d["prices"].update(corporate_actions=["Split"]), "at most 0 items"),
        (lambda d: d["rules"].update(source="missing"), "must cite a known source"),
        (lambda d: d["rules"].update(settlement_sessions=4), "extend past settlement"),
        (
            lambda d: d["rules"].update(ticks=[{"from_vnd": 10, "tick_vnd": 1}]),
            "start at zero",
        ),
        (lambda d: d["fees"].update(broker_bp=-1), "greater than or equal"),
        (lambda d: d["index"]["closes"].pop(), "index closes must match"),
        (lambda d: d["sources"][0].update(url="http://issuer.example"), "https"),
        (lambda d: d["sources"][0].update(excerpt="a" * 401), "400 characters"),
        (lambda d: d["outcome"][0].update(text="Bạn nên mua ngay."), "filter"),
        (lambda d: d.update(topics=["topic_missing"]), "unknown topics"),
        (lambda d: d.update(reviewed="false"), "boolean"),
    ],
)
def test_event_loader_rejects_invalid_content(
    tmp_path: Path, change: Callable[[dict[str, Any]], Any], message: str
) -> None:
    path = tmp_path / "event_fixture.yaml"
    draft = yaml.safe_load((FIXTURES / path.name).read_text())
    change(draft)
    path.write_text(yaml.safe_dump(draft))
    with pytest.raises(ContentError, match=message):
        load_events(tmp_path, production=False, topics=TOPICS, rejects=REJECTS)


def test_production_ignores_unreviewed_drafts(tmp_path: Path) -> None:
    path = tmp_path / "event_fixture.yaml"
    content = (FIXTURES / path.name).read_text()
    path.write_text(content)
    other = tmp_path / "event_draft.yaml"
    other.write_text(
        content.replace("event_fixture", "event_draft").replace(
            "reviewed: true", "reviewed: false"
        )
    )
    assert set(
        load_events(tmp_path, production=False, topics=TOPICS, rejects=REJECTS)
    ) == {"event_fixture", "event_draft"}
    other.write_text("reviewed: false\n")
    assert list(
        load_events(tmp_path, production=True, topics=TOPICS, rejects=REJECTS)
    ) == ["event_fixture"]
