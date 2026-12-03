"""Beginner help copy (F1 “Beginner help”, F9 stages, F10 fictional; P8.16)."""

import json
import re
from collections.abc import Iterator
from typing import Any

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.main import DEFAULT_CONFIG_DIR
from app.settings import BACKEND_DIR

COPY = json.loads(
    (BACKEND_DIR.parent / "frontend" / "src" / "copy" / "vi.json").read_text()
)
REJECTS = RecommendationFilter(load_config(DEFAULT_CONFIG_DIR).filter).rejects

# F1: the terms the glossary has at least.
TERMS = [
    "stock",
    "ticker",
    "exchange",
    "session",
    "reference",
    "ceiling",
    "floor",
    "open",
    "close",
    "high",
    "low",
    "lot",
    "tick",
    "lo",
    "ato",
    "atc",
    "order_fill",
    "settlement",
    "broker_fee",
    "sale_tax",
    "virtual_money",
    "allocation",
    "primary_source",
    "press",
    "disclosure",
    "price_chart",
    "candle",
    "market_index",
]

# F1 “Walkthrough”: the parts and steps, as `frontend/src/state/tour.ts` lists them.
TOUR_TS = (BACKEND_DIR.parent / "frontend" / "src" / "state" / "tour.ts").read_text()


def tour_steps() -> dict[str, list[str]]:
    steps: dict[str, list[str]] = {}
    for part in ("path", "event", "lesson"):
        block = re.search(rf"\n  {part}: \[(.*?)\n  \]", TOUR_TS, re.DOTALL)
        assert block, part
        steps[part] = re.findall(r'id: "(\w+)"', block.group(1))
    return steps


def texts(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    else:
        for child in value.values() if isinstance(value, dict) else value:
            yield from texts(child)


def test_every_term_has_a_title_body_and_match_words() -> None:
    glossary = COPY["glossary"]
    assert set(TERMS) <= set(glossary)
    for term in glossary.values():
        assert set(term) == {"title", "body", "match"}
        assert term["title"] and term["body"] and term["match"]
    words = [w.casefold() for term in glossary.values() for w in term["match"]]
    assert len(words) == len(set(words)), "a word stands for one term only"


def test_walkthrough_has_copy_for_every_step() -> None:
    tour = COPY["tour"]
    for part, steps in tour_steps().items():
        assert steps, part
        for step in steps:
            assert tour[part][step]["title"] and tour[part][step]["body"]
    assert tour["open"] and tour["offer"] and tour["diagram"]


def test_stage_and_fictional_copy_follows_the_spec() -> None:
    for stage in (1, 2, 3):
        assert COPY["path"][f"stage_{stage}_title"]
        assert COPY["path"][f"stage_{stage}_goal"]
    event = COPY["event"]
    assert event["fictional_label"] and event["watch_note"]
    assert event["fictional_note"] == (
        "Sự kiện hư cấu để luyện tập. "
        "Công ty, mã cổ phiếu, nguồn và giá đều không có thật."
    )
    assert event["fictional_sim_note"] == (
        "Khớp lệnh mô phỏng đơn giản theo giá hư cấu của phiên, "
        "chưa tính khối lượng và thứ tự lệnh. Phí môi giới là mức minh hoạ."
    )


def test_help_copy_passes_the_recommendation_filter() -> None:
    added = [
        COPY["glossary"],
        COPY["tour"],
        {k: v for k, v in COPY["path"].items() if k.startswith("stage_")},
        COPY["event"]["fictional_note"],
        COPY["event"]["fictional_sim_note"],
        COPY["event"]["watch_note"],
    ]
    assert [text for part in added for text in texts(part) if REJECTS(text)] == []
