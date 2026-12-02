from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.main import DEFAULT_CONFIG_DIR
from app.practice.events import load_event, load_events, return_bp
from app.practice.scenarios import ContentError

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events" / "library"
TOPICS = {"topic_event_vs_price", "topic_exclusive_tip"}
REJECTS = RecommendationFilter(load_config(DEFAULT_CONFIG_DIR).filter).rejects


def test_event_keeps_only_predecision_closes_for_before_view() -> None:
    event = load_event(FIXTURES / "event_fixture.yaml", topics=TOPICS, rejects=REJECTS)
    assert [close.close_vnd for close in event.before_closes] == [19000, 20000]
    assert event.before_closes[-1].date == event.decision_date


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["context"][0].update(sources=[]), "at least 1 item"),
        (lambda d: d["outcome"][0].update(sources=["s9"]), "unknown sources"),
        (lambda d: d["context"][0].update(sources=["s2"]), "hindsight"),
        (lambda d: d["prices"]["closes"].pop(0), "cover the window"),
        (lambda d: d["prices"]["closes"].reverse(), "ascending order"),
        (lambda d: d.update(return_bp=1), "return_bp"),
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


def test_return_basis_points_round_ties_away_from_zero() -> None:
    assert return_bp(20_000, 20_001) == 1
    assert return_bp(20_000, 19_999) == -1
