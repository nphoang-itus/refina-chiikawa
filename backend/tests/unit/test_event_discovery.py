"""The event discovery tool (F10 “Event tool”, step 0) with fake providers."""

import asyncio
import random
import shutil
import unicodedata
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]
from tools.events import discover
from tools.events.discovery import (
    CONTEXT_SCHEMA,
    JUDGE_FLAGS,
    JUDGE_SCHEMA,
    OUTCOME_SCHEMA,
    PLAN_SCHEMA,
    Discovery,
    Rejected,
    Target,
)
from tools.events.drafts import write_draft

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.main import DEFAULT_CONFIG_DIR, DEFAULT_EVENT_DIR
from app.practice.events import Company, Event, load_event
from app.text.sentences import split_sentences
from app.verification.validate import Document

CONFIG = load_config(DEFAULT_CONFIG_DIR)
DISCOVERY = discover.load_discovery_config()
REJECTS = RecommendationFilter(CONFIG.filter).rejects
SOURCE = next(s for s in CONFIG.sources.sources if s.domain == "fpt.com")
assert SOURCE.entity is not None
PRICED = yaml.safe_load(
    (DEFAULT_EVENT_DIR / "event_fpt_nvidia_ai_factory.yaml").read_text("utf-8")
)
DECISION: date = Event.model_validate(PRICED).decision_date
FIRST = "FPT công bố ký thỏa thuận hợp tác chiến lược về trí tuệ nhân tạo."
SECOND = "Theo thỏa thuận, hai bên sẽ cùng xây dựng một trung tâm tính toán mới."
LATER = "FPT cho biết đã bắt đầu triển khai giai đoạn đầu của thỏa thuận này."


def document(url: str, day: date, *lines: str) -> Document:
    text = unicodedata.normalize("NFC", "\n".join(lines))
    return Document(
        url,
        url,
        "FPT công bố",
        SOURCE,
        day,
        datetime(2026, 1, 1, tzinfo=UTC),
        text,
        tuple(split_sentences(text)),
    )


ANNOUNCEMENT = document("https://fpt.com/a", DECISION, FIRST, SECOND)
FOLLOW_UP = document("https://fpt.com/b", DECISION + timedelta(days=9), LATER)


class Model:
    def __init__(self, **changes: Any) -> None:
        passed = {**dict.fromkeys(JUDGE_FLAGS, True), "problem": ""}
        self.answers: dict[int, dict[str, Any]] = {
            id(PLAN_SCHEMA): {"query": "FPT hợp tác"},
            id(CONTEXT_SCHEMA): {"sentences": [1, 2], "keywords": "hợp tác"},
            id(OUTCOME_SCHEMA): {"sentences": [1]},
            id(JUDGE_SCHEMA): passed,
        }
        for name, schema in (("context", CONTEXT_SCHEMA), ("judge", JUDGE_SCHEMA)):
            if name in changes:
                self.answers[id(schema)] = {**self.answers[id(schema)], **changes[name]}

    def ask(self, system: str, user: str, schema: dict[str, object]) -> dict[str, Any]:
        return self.answers[id(schema)]


class Reader:
    def __init__(self, later: list[Document]) -> None:
        self.later = later

    async def find(
        self, query: str, domains: frozenset[str], between: tuple[date, date]
    ) -> list[Document]:
        return self.later if between[0] > DECISION else [ANNOUNCEMENT]


class Market:
    async def session_on_or_after(self, company: Company, day: date) -> date | None:
        return day

    async def window(self, company: Company, decision: date) -> Any:
        event = Event.model_validate(PRICED)
        return event.prices, event.index


def attempt(
    model: Model | None = None,
    later: list[Document] | None = None,
    existing: tuple[tuple[str, date], ...] = (),
) -> dict[str, Any]:
    discovery = Discovery(
        DISCOVERY,
        model or Model(),
        Reader([FOLLOW_UP] if later is None else later),
        Market(),
        rejects=REJECTS,
        existing=existing,
        today=date(2026, 6, 1),
    )
    assert SOURCE.entity is not None
    target = Target(
        "fpt.com", SOURCE.entity, "basic", None, "công bố hợp tác", DECISION.year
    )
    return asyncio.run(discovery.attempt(target))


def test_a_passing_candidate_is_an_unreviewed_verbatim_draft(tmp_path: Path) -> None:
    draft = attempt()
    assert draft["reviewed"] is False
    assert draft["title"] == f"FPT: thông tin công bố ngày {DECISION:%d/%m/%Y}"
    assert [s["text"] for s in draft["context"]] == [FIRST, SECOND]
    assert [s["text"] for s in draft["outcome"]] == [LATER]
    excerpts = {s["id"]: s.get("excerpt") for s in draft["sources"]}
    for sentence in (*draft["context"], *draft["outcome"]):
        assert excerpts[sentence["sources"][0]] == sentence["text"]
    path = tmp_path / f"{draft['id']}.yaml"
    write_draft(path, draft)
    event = load_event(path, topics=set(draft["topics"]), rejects=REJECTS)
    assert event.decision_date == DECISION


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"model": Model(context={"sentences": [9, 1]})}, "select"),
        ({"model": Model(context={"sentences": [1]})}, "context"),
        ({"model": Model(judge={"outcome_follows": False})}, "judge"),
        ({"later": []}, "outcome"),
        ({"later": [ANNOUNCEMENT]}, "outcome"),
        ({"existing": (("FPT", DECISION),)}, "duplicate"),
    ],
)
def test_candidates_that_do_not_meet_the_need_are_filtered(
    kwargs: dict[str, Any], code: str
) -> None:
    with pytest.raises(Rejected, match=f"^{code}:"):
        attempt(**kwargs)


def test_targets_follow_learner_demand_before_library_gaps() -> None:
    demand = {"short": {"advanced": 4}, "habits": {"buy_after_fall": 3}}
    targets = discover.plan_targets(
        DISCOVERY, CONFIG, [], demand, 3, date(2026, 6, 1), random.Random(1)
    )
    assert (targets[0].level, targets[0].habit) == ("advanced", "buy_after_fall")
    assert {t.level for t in targets} == {"advanced"}
    assert all(t.domain in DISCOVERY.companies for t in targets)


def test_only_approval_moves_a_draft_into_the_library(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pending, library = tmp_path / "pending", tmp_path / "library"
    pending.mkdir()
    library.mkdir()
    draft = attempt()
    write_draft(pending / f"{draft['id']}.yaml", draft)
    monkeypatch.setattr(discover, "PENDING", pending)

    async def verified(*_: object) -> None:
        return None

    monkeypatch.setattr(discover, "_verify", verified)
    assert LATER in discover.describe(draft)
    path = discover.approve(draft["id"], library)
    assert yaml.safe_load(path.read_text("utf-8"))["reviewed"] is True
    assert not list(pending.iterdir())
    shutil.rmtree(library)
    with pytest.raises(ValueError, match="no pending draft"):
        discover.approve(draft["id"], library)


def test_a_sentence_leaning_on_the_one_before_is_not_offered() -> None:
    leaning = document("https://fpt.com/c", DECISION, "Đây là " + SECOND)
    discovery = Discovery(
        DISCOVERY,
        Model(),
        Reader([]),
        Market(),
        rejects=REJECTS,
        existing=(),
        today=date(2026, 6, 1),
    )
    assert discovery._listing([leaning]) == ("", [])
