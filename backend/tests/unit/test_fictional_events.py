"""Fictional lessons of the learning path (F10 “Fictional events”, P15.9)."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.path import check_invented, check_path
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_SCENARIO_DIR
from app.practice.events import load_events, load_fictional_events
from app.practice.scenarios import ContentError, load_scenarios

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events" / "fictional"
TOPICS = {"topic_event_vs_price", "topic_exclusive_tip"}
REJECTS = RecommendationFilter(load_config(DEFAULT_CONFIG_DIR).filter).rejects


def write(tmp_path: Path, change: Callable[[dict[str, Any]], Any]) -> Path:
    draft = yaml.safe_load((FIXTURES / "event_fiction.yaml").read_text())
    change(draft)
    (tmp_path / "event_fiction.yaml").write_text(
        yaml.safe_dump(draft, allow_unicode=True)
    )
    return tmp_path


def load(directory: Path) -> Any:
    return load_fictional_events(directory, topics=TOPICS, rejects=REJECTS)


def test_fictional_events_load_apart_from_the_real_library() -> None:
    events = load(FIXTURES)
    assert list(events) == ["event_fiction"]
    assert events["event_fiction"].topic == "topic_event_vs_price"
    # Production hides unreviewed real events; fictional ones are not "reviewed".
    assert load_events(FIXTURES, production=True, topics=TOPICS, rejects=REJECTS) == {}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d["sources"][0].update(url="https://x.example"), "Extra inputs"),
        (lambda d: d["sources"][0].update(publisher="Báo thật"), "pattern"),
        (lambda d: d["company"].update(ticker="VIC"), "pattern"),
        (lambda d: d["company"].update(name="Công ty CP Bến Mơ"), "pattern"),
        (lambda d: d["index"].update(name="VN-Index"), "index"),
        (lambda d: d["prices"].update(source_url="https://x.example"), "Extra inputs"),
        (lambda d: d["prices"]["sessions"][1].update(open=19550), "off its tick"),
        (
            lambda d: d["prices"]["sessions"][1].update(ceiling=20400),
            "ceiling or floor",
        ),
        (
            lambda d: d["prices"]["sessions"][2].update(
                reference=20500, ceiling=21900, floor=19100
            ),
            "reference differs",
        ),
        (lambda d: d["context"][0].update(sources=["s2"]), "hindsight"),
        (lambda d: d["outcome"][0].update(text="Bạn nên mua ngay."), "filter"),
        (lambda d: d.update(form="free"), "form"),
        (lambda d: d.update(fictional=False), "fictional"),
        (lambda d: d.update(stage=4), "stage"),
    ],
)
def test_loader_rejects_invalid_fictional_content(
    tmp_path: Path, change: Callable[[dict[str, Any]], Any], message: str
) -> None:
    with pytest.raises(ContentError, match=message):
        load(write(tmp_path, change))


def test_order_is_shared_with_scenarios_and_stage_never_goes_back(
    tmp_path: Path,
) -> None:
    scenarios = load_scenarios(DEFAULT_SCENARIO_DIR)
    lessons = check_path(scenarios, load(FIXTURES))
    assert [lesson.id for lesson in lessons][-1] == "event_fiction"
    with pytest.raises(ContentError, match="order"):
        check_path(scenarios, load(write(tmp_path, lambda d: d.update(order=2))))
    later = {
        key: item.model_copy(update={"stage": 3}) for key, item in scenarios.items()
    }
    with pytest.raises(ContentError, match="stage"):
        check_path(later, load(FIXTURES))


@pytest.mark.parametrize("real", ["Bến Mơ", "BEMO", "Báo Chợ Phiên"])
def test_names_of_real_issuers_are_refused(real: str) -> None:
    check_invented(load(FIXTURES), ["Vingroup", "VIC"])
    with pytest.raises(ContentError, match="real company"):
        check_invented(load(FIXTURES), [real])
