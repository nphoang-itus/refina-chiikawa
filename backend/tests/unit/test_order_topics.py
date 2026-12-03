"""Order topics (F9 “Topics”, F10 order levels): rules sources and the check question."""

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.topics import Topic, check_concepts, load_topics
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_TOPIC_DIR
from app.practice.events import load_events
from app.practice.scenarios import ContentError
from app.settings import BACKEND_DIR

ORDER_TOPICS = ("topic_lot_and_tick", "topic_price_band", "topic_fees_tax_settlement")
CONFIG = load_config(DEFAULT_CONFIG_DIR)


def raw(name: str) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(
        (DEFAULT_TOPIC_DIR / f"{name}.yaml").read_text()
    )
    return data


@pytest.mark.parametrize("name", ORDER_TOPICS)
def test_order_topics_cite_rules_and_have_a_check_question(name: str) -> None:
    topic = load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning)[name]
    assert topic.check is not None
    assert topic.check.id not in {q.id for q in topic.questions}
    assert topic.sources and any(point.sources for point in topic.key_points)
    cited = {sid for point in topic.key_points for sid in point.sources}
    assert cited == {source.id for source in topic.sources}


def test_every_event_is_tagged_with_order_topics() -> None:
    topics = set(load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning))
    events = load_events(
        BACKEND_DIR / "content" / "events",
        production=True,
        topics=topics,
        rejects=RecommendationFilter(CONFIG.filter).rejects,
    )
    assert events
    for event in events.values():
        assert event.topic == "topic_event_vs_price"
        assert {"topic_lot_and_tick", "topic_fees_tax_settlement"} <= set(event.topics)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["key_points"][0].update(sources=["s99"]), "unknown sources"),
        (lambda d: d["sources"].append(copy.deepcopy(d["sources"][0])), "unique"),
        (lambda d: d["check"].update(id=d["questions"][0]["id"]), "not be in the bank"),
        (lambda d: d["check"].update(text="Không có dấu hỏi"), "check.text"),
    ],
)
def test_topic_schema_rejects_bad_sources_and_check(change: Any, message: str) -> None:
    data = raw("topic_lot_and_tick")
    change(data)
    with pytest.raises(ValueError, match=message):
        Topic.model_validate(data)


def test_loader_reports_bad_topic_file(tmp_path: Path) -> None:
    data = raw("topic_price_band")
    data["key_points"][0]["sources"] = ["s42"]
    (tmp_path / "topic_price_band.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True)
    )
    with pytest.raises(ContentError, match="unknown sources"):
        load_topics(tmp_path, CONFIG.app.learning)


def test_concepts_map_to_topics_with_a_check_question() -> None:
    topics = load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning)
    concepts = CONFIG.app.learning.concepts
    assert set(concepts) == {
        "lot_and_tick",
        "price_band",
        "settlement",
        "fees_tax",
        "locked_session",
    }
    check_concepts(topics, concepts)
    with pytest.raises(ContentError, match="unknown topic"):
        check_concepts(topics, {"lot_and_tick": "topic_missing"})
    with pytest.raises(ContentError, match="no check question"):
        check_concepts(topics, {"x": "topic_exclusive_tip"})
