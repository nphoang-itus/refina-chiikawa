"""The authored beginner lessons (F9 stages, F2, F10; P8.7 and P8.8)."""

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.path import check_invented, check_path
from app.learning.topics import check_topics, load_topics
from app.main import (
    DEFAULT_CONFIG_DIR,
    DEFAULT_EVENT_DIR,
    DEFAULT_SCENARIO_DIR,
    DEFAULT_TOPIC_DIR,
)
from app.practice.events import FictionalEvent, load_fictional_events
from app.practice.orders import BuyOrder, EventOrder, simple_order, simulate_order
from app.practice.scenarios import load_scenarios

CONFIG = load_config(DEFAULT_CONFIG_DIR)
REJECTS = RecommendationFilter(CONFIG.filter).rejects
TOPICS = load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning)
SCENARIOS = load_scenarios(DEFAULT_SCENARIO_DIR)
EVENTS = load_fictional_events(DEFAULT_EVENT_DIR, topics=set(TOPICS), rejects=REJECTS)
BUDGET = 50_000_000

# F9 “Stages”: stage, topic and kind (order form) of lessons A to J.
STAGES = [
    (1, "topic_exclusive_tip", "scenario"),
    (1, "topic_event_vs_price", "scenario"),
    (1, "topic_source_origin", "scenario"),
    (2, "topic_reading_prices", "watch"),
    (2, "topic_lot_and_tick", "simple"),
    (2, "topic_price_band", "simple"),
    (3, "topic_fees_tax_settlement", "simple"),
    (3, "topic_order_types", "limit"),
    (3, "topic_virtual_share", "simple"),
    (3, "topic_whole_event", "full"),
]


def lesson(topic: str) -> FictionalEvent:
    return next(event for event in EVENTS.values() if event.topic == topic)


def test_the_path_follows_the_stage_table() -> None:
    check_topics(TOPICS, SCENARIOS, REJECTS)
    lessons = check_path(SCENARIOS, EVENTS)
    assert [
        (
            item.stage,
            item.topic,
            item.form if isinstance(item, FictionalEvent) else "scenario",
        )
        for item in lessons
    ] == STAGES
    check_invented(
        EVENTS,
        [
            name
            for source in CONFIG.sources.sources
            if source.entity is not None
            for name in (
                source.entity.name,
                source.entity.ticker,
                *source.entity.aliases,
            )
        ],
    )


def test_lesson_c_shows_a_primary_notice_beside_a_later_article() -> None:
    notice, article = SCENARIOS["scenario_c"].evidence
    assert (notice.kind, article.kind) == ("primary", "press")
    assert notice.published_at and article.published_at
    assert notice.published_at < article.published_at


def test_the_price_band_lesson_meets_a_ceiling_locked_session() -> None:
    event = lesson("topic_price_band")
    sessions = event.prices.sessions
    buy = sessions[event.prices.window.before + 1]
    assert buy.low == buy.ceiling
    order = simple_order(BUDGET, event.rules.lot, buy.ceiling, 15, sessions[-1].date)
    result = simulate_order(event, BUDGET, order).historical
    assert result.buy is not None and not result.buy.filled


def test_the_fees_lesson_loses_money_although_the_price_rose() -> None:
    event = lesson("topic_fees_tax_settlement")
    sessions = event.prices.sessions
    buy = sessions[event.prices.window.before + 1]
    assert sessions[-1].close > buy.open
    order = simple_order(BUDGET, event.rules.lot, buy.ceiling, 15, sessions[-1].date)
    assert simulate_order(event, BUDGET, order).historical.profit < 0


def test_the_order_type_lesson_separates_opening_and_limit_orders() -> None:
    event = lesson("topic_order_types")
    buy = event.prices.sessions[event.prices.window.before + 1]
    assert buy.low < buy.reference < buy.open
    for price, filled in ((buy.reference, True), (buy.floor, False)):
        order = EventOrder(shares=100, buy=BuyOrder(type="LO", price_vnd=price))
        fill = simulate_order(event, BUDGET, order).historical.buy
        assert fill is not None and fill.filled is filled


def test_the_last_lesson_has_an_invented_index() -> None:
    event = lesson("topic_whole_event")
    assert event.index is not None and event.index.name == "Chỉ số giả định"
