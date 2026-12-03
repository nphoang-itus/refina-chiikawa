"""The beginner glossary (F1) is fixed copy in the frontend; it must pass the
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
