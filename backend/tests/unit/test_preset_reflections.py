"""Every authored preset reason has its own reflection (F2 content check, P4.8)."""

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.topics import load_topics
from app.main import (
    DEFAULT_CONFIG_DIR,
    DEFAULT_EVENT_DIR,
    DEFAULT_SCENARIO_DIR,
    DEFAULT_TOPIC_DIR,
)
from app.practice.events import BaseEvent, load_events, load_fictional_events
from app.practice.scenarios import Scenario, load_scenarios

CONFIG = load_config(DEFAULT_CONFIG_DIR)
REJECTS = RecommendationFilter(CONFIG.filter).rejects


def authored() -> list[Scenario | BaseEvent]:
    topics = set(load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning))
    return [
        *load_scenarios(DEFAULT_SCENARIO_DIR).values(),
        *load_events(
            DEFAULT_EVENT_DIR, production=False, topics=topics, rejects=REJECTS
        ).values(),
        *load_fictional_events(
            DEFAULT_EVENT_DIR, topics=topics, rejects=REJECTS
        ).values(),
    ]


def test_every_preset_reason_has_an_authored_reflection() -> None:
    missing = {
        item.id: sorted({r.id for r in item.reasons} - set(item.curated.by_reason))
        for item in authored()
    }
    assert {key: ids for key, ids in missing.items() if ids} == {}


def test_choice_leads_pass_the_recommendation_filter() -> None:
    assert [
        t for t in CONFIG.app.choice_leads.model_dump().values() if REJECTS(t)
    ] == []
