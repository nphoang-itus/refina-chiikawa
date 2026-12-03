"""Personalised lesson (F9 “Lesson”): one checked AI lesson or the authored one."""

import re
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..config import LessonLimits
from ..errors import ApiError
from ..guardrails.recommendation_filter import RecommendationFilter
from ..prompts import Prompt
from ..providers.llm_bedrock import LanguageModel, LlmInvalidOutput, LlmUnavailable
from ..quotas import QuotaCharge
from ..text.spans import locate
from .habits import HabitId, HabitNote
from .mastery import Level
from .topics import Topic

type LessonMode = Literal["ai", "authored"]
type FallbackReason = Literal["no_consent", "ai_unavailable", "invalid_output"]

TICKER = re.compile(r"\b[A-Z][A-Z0-9]{2}\b")
# Exchange and order terms that look like codes but name no company (F9 check 5, F11 rule 4).
MARKET_TERMS = frozenset({"HNX", "HOSE", "UPCOM", "UPCoM", "ATO", "ATC", "LO", "VND"})
WORDS = re.compile(r"[^\W_]+|[^\w\s]")


def codes(text: str) -> list[str]:
    """Ticker-like tokens in ``text`` other than market terms."""
    return [token for token in TICKER.findall(text) if token not in MARKET_TERMS]


def _capitalised_runs(text: str) -> list[list[str]]:
    """Runs of two or more consecutive words that start with a capital letter."""
    runs: list[list[str]] = []
    current: list[str] = []
    for token in [*WORDS.findall(text), "."]:
        if token[0].isalpha() and token[0].isupper() and token not in MARKET_TERMS:
            current.append(token)
            continue
        if len(current) >= 2:
            runs.append(current)
        current = []
    return runs


class LessonSectionOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    heading: str
    body: str
    key_point_ids: list[str]


class PersonalOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    span: str
    text: str


class HabitOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    habit_id: HabitId
    text: str


class LessonOutput(BaseModel):
    """The forced tool's input schema for the ``lesson`` task."""

    model_config = ConfigDict(extra="forbid")

    sections: list[LessonSectionOutput]
    personal: PersonalOutput | None = None
    habit: HabitOutput | None = None


@dataclass(frozen=True)
class LessonSection:
    heading: str
    body: str
    key_point_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Personal:
    span: str | None
    text: str


@dataclass(frozen=True)
class LessonResult:
    sections: tuple[LessonSection, ...]
    personal: Personal | None
    mode: LessonMode
    fallback_reason: FallbackReason | None
    habit: HabitOutput | None = None


@dataclass(frozen=True)
class LessonInput:
    """What the model sees; its text is also the entity allowlist (check 5)."""

    title: str
    summary: str
    choice: str
    allocation_pct: Decimal
    reason: str | None
    mastery: Level
    context: list[str] = field(default_factory=list)
    event_company: tuple[str, str] | None = None
    generated_names: tuple[str, str, str, str] | None = None
    habit_notes: dict[str, HabitNote] = field(default_factory=dict)
    reason_is_custom: bool = False

    def text(self, topic: Topic) -> str:
        return "\n".join(
            [
                self.title,
                self.summary,
                *self.context,
                topic.title,
                *(k.text for k in topic.key_points),
            ]
        )


def names_outside(text: str, allowed: str, ticker: str | None = None) -> bool:
    folded = allowed.casefold()
    tickers = codes(text)
    if ticker is None and any(token not in allowed for token in tickers):
        return True
    if ticker is not None and any(token != ticker for token in tickers):
        return True
    for words in _capitalised_runs(text):
        # The first word may only be capitalised because it starts a sentence.
        if " ".join(words).casefold() in folded:
            continue
        if len(words) > 2 and " ".join(words[1:]).casefold() in folded:
            continue
        return True
    return False


def check_lesson(
    output: LessonOutput,
    topic: Topic,
    data: LessonInput,
    recommendation_filter: RecommendationFilter,
    limits: LessonLimits,
) -> tuple[tuple[LessonSection, ...], Personal | None, HabitOutput | None] | None:
    """F9 checks 1–5 in order; ``None`` means ``invalid_output``."""
    sections = output.sections
    if not limits.min_sections <= len(sections) <= limits.max_sections:
        return None
    cited: set[str] = set()
    for section in sections:
        heading, body = section.heading.strip(), section.body.strip()
        if not heading or not body:
            return None
        if len(heading) > limits.heading_max_chars or len(body) > limits.body_max_chars:
            return None
        if not section.key_point_ids or not set(section.key_point_ids) <= (
            topic.key_point_ids
        ):
            return None
        cited.update(section.key_point_ids)
    if len(cited) < 2:
        return None
    personal: Personal | None = None
    if output.personal is not None:
        if data.reason is None:
            return None
        span = locate(data.reason, output.personal.span)
        text = output.personal.text.strip()
        if span is None or not text or len(text) > limits.personal_max_chars:
            return None
        personal = Personal(span, text)
    habit = None
    if output.habit is not None:
        text = output.habit.text.strip()
        if (
            output.habit.habit_id not in data.habit_notes
            or not text
            or len(text) > limits.habit_max_chars
        ):
            return None
        habit = HabitOutput(habit_id=output.habit.habit_id, text=text)
    texts = [s.heading for s in sections] + [s.body for s in sections]
    if personal is not None:
        texts.append(personal.text)
    if habit is not None:
        texts.append(habit.text)
    if data.reason_is_custom and data.reason:
        # The response may display the cited span, but saved prose must not copy it.
        quotes = [data.reason]
        if personal is not None and personal.span:
            quotes.append(personal.span)
        if any(locate(text, quote) is not None for quote in quotes for text in texts):
            return None
    if any(recommendation_filter.rejects(text) for text in texts):
        return None
    allowed = data.text(topic)
    ticker = None
    if data.generated_names is not None:
        allowed = "\n".join(data.generated_names)
        if any(codes(text) for text in texts):
            return None
    elif data.event_company is None:
        allowed += "\n" + (data.reason or "")
    else:
        company, ticker = data.event_company
        allowed += "\n" + company
    if any(names_outside(text, allowed, ticker) for text in texts):
        return None
    return (
        tuple(
            LessonSection(s.heading.strip(), s.body.strip(), tuple(s.key_point_ids))
            for s in sections
        ),
        personal,
        habit,
    )


def authored(topic: Topic, why: FallbackReason) -> LessonResult:
    return LessonResult(
        tuple(LessonSection(s.heading, s.body) for s in topic.lesson),
        None,
        "authored",
        why,
    )


async def write_lesson(
    *,
    topic: Topic,
    data: LessonInput,
    ai_consent: bool,
    quota: QuotaCharge,
    llm: LanguageModel,
    prompt: Prompt,
    recommendation_filter: RecommendationFilter,
    limits: LessonLimits,
) -> LessonResult:
    if not ai_consent:
        return authored(topic, "no_consent")
    user = prompt.render(
        topic_title=topic.title,
        key_points="\n".join(f"{k.id}: {k.text}" for k in topic.key_points),
        title=data.title,
        summary=data.summary,
        context="\n".join(data.context) or "-",
        choice=data.choice,
        allocation_pct=data.allocation_pct,
        mastery=data.mastery,
        reason=data.reason or "",
        habit_notes="\n".join(
            f"{key}: {'; '.join(note.points)}" for key, note in data.habit_notes.items()
        )
        or "-",
        habit_max_chars=limits.habit_max_chars,
    )
    try:
        generation = await llm.generate(
            "lesson", prompt.system, user, LessonOutput, quota=quota
        )
    except LlmInvalidOutput:
        return authored(topic, "invalid_output")
    except LlmUnavailable:
        return authored(topic, "ai_unavailable")
    except ApiError as error:
        if error.status in {429, 503}:  # kill switch, daily cap, lesson quota
            return authored(topic, "ai_unavailable")
        raise
    checked = check_lesson(generation.value, topic, data, recommendation_filter, limits)
    if checked is None:
        return authored(topic, "invalid_output")
    sections, personal, habit = checked
    return LessonResult(sections, personal, "ai", None, habit)
