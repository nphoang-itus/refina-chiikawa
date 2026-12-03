"""Content for progressive practice: habit notes (P8.13), the names pool and the
`scenario` prompt (P8.15). Loaders and runtime checks come with P16."""

import re
import unicodedata
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.topics import load_topics
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_TOPIC_DIR
from app.practice.events import load_events
from app.prompts import load_prompt
from app.settings import BACKEND_DIR

CONTENT = BACKEND_DIR / "content"
CONFIG = load_config(DEFAULT_CONFIG_DIR)
REJECTS = RecommendationFilter(CONFIG.filter).rejects
HABITS = ("buy_after_rise", "buy_after_fall", "large_share")


def fold(text: str) -> str:
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return " ".join(
        "".join(c for c in text if not unicodedata.combining(c)).lower().split()
    )


def events() -> dict[str, Any]:
    topics = set(load_topics(DEFAULT_TOPIC_DIR, CONFIG.app.learning))
    return load_events(
        CONTENT / "events", production=True, topics=topics, rejects=REJECTS
    )


@pytest.mark.parametrize("habit", HABITS)
def test_habit_note_is_short_and_neutral(habit: str) -> None:
    data = yaml.safe_load((CONTENT / "habits" / f"{habit}.yaml").read_text())
    assert data["id"] == habit
    assert 2 <= len(data["points"]) <= 4
    for point in data["points"]:
        assert isinstance(point, str) and point.strip()
        assert not REJECTS(point)


def test_habit_files_and_event_tags_match() -> None:
    files = {path.stem for path in (CONTENT / "habits").glob("*.yaml")}
    assert files == set(HABITS)
    tagged = {habit for event in events().values() for habit in event.habits}
    assert tagged <= files
    assert tagged == files


def names() -> dict[str, list[str]]:
    data: dict[str, list[str]] = yaml.safe_load(
        (CONTENT / "fictional_names.yaml").read_text()
    )
    return data


def test_names_pool_is_large_enough_and_unique() -> None:
    pool = names()
    assert set(pool) == {"companies", "groups", "people"}
    assert len(pool["companies"]) >= 8 and len(pool["groups"]) >= 4
    assert len(pool["people"]) >= 8
    every = [name for group in pool.values() for name in group]
    assert len({fold(name) for name in every}) == len(every)


def test_names_are_invented() -> None:
    real: set[str] = set()
    for source in CONFIG.sources.sources:
        entity = source.entity
        if entity is not None:
            real |= {fold(entity.name), *(fold(a) for a in entity.aliases)}
            real.add(fold(entity.ticker))
    for event in events().values():
        real |= {fold(event.company.name), fold(event.company.ticker)}
    for name in (name for group in names().values() for name in group):
        words = set(re.findall(r"\w+", fold(name)))
        assert not re.search(r"\b[A-Z0-9]{3}\b", name), name
        assert not REJECTS(name), name
        for other in real:
            other_words = set(re.findall(r"\w+", other))
            # A real name may not appear inside an invented one.
            assert not (other_words and other_words <= words), (name, other)


def test_scenario_prompt_has_data_slots_only_in_the_user_part() -> None:
    prompt = load_prompt("scenario")
    assert prompt.name == "scenario.v1"
    assert "{" not in prompt.system
    text = prompt.render(
        topic_title="T",
        key_points="k1: A",
        habit_note="",
        company="C",
        group="G",
        people="P1, P2",
        level="basic",
        limits="title_max_chars: 80",
    )
    assert "<limits>\ntitle_max_chars: 80\n</limits>" in text
