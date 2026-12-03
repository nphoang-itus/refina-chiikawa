"""The beginner glossary and tour (F1) are fixed copy in the frontend; they pass the
recommendation filter (F6) like every other authored text."""

import json

import pytest

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.settings import BACKEND_DIR

COPY = BACKEND_DIR.parent / "frontend" / "src" / "copy" / "vi.json"
GLOSSARY: dict[str, dict[str, object]] = json.loads(COPY.read_text("utf-8"))["glossary"]
REJECTS = RecommendationFilter(load_config(BACKEND_DIR / "config").filter).rejects


@pytest.mark.parametrize("term", sorted(GLOSSARY))
def test_glossary_term_passes_the_recommendation_filter(term: str) -> None:
    entry = GLOSSARY[term]
    for field in ("title", "body"):
        text = entry[field]
        assert isinstance(text, str) and text, (term, field)
        assert not REJECTS(text), (term, field, text)
    match = entry["match"]
    assert isinstance(match, list) and match, term


def _texts(node: object, key: str = "tour") -> list[tuple[str, str]]:
    if isinstance(node, str):
        return [(key, node)]
    if isinstance(node, dict):
        return [item for k, v in node.items() for item in _texts(v, f"{key}.{k}")]
    return []


TOUR = _texts(json.loads(COPY.read_text("utf-8"))["tour"])


@pytest.mark.parametrize(("key", "text"), TOUR, ids=[key for key, _ in TOUR])
def test_tour_copy_passes_the_recommendation_filter(key: str, text: str) -> None:
    assert not REJECTS(text), (key, text)
