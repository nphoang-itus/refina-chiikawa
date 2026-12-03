"""Practice reflection (F2 “Reflection”): one AI reflection or a curated fallback."""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..errors import ApiError
from ..guardrails.recommendation_filter import RecommendationFilter
from ..prompts import Prompt
from ..providers.llm_bedrock import LanguageModel, LlmInvalidOutput, LlmUnavailable
from ..text.spans import locate
from .events import BaseEvent, EventChoice
from .scenarios import Choice, Reflection, Scenario

MAX_REASON_CHARS = 1000
MAX_REFLECTION_CHARS = 300
MAX_QUESTION_CHARS = 200

type ReflectionMode = Literal["none", "ai", "curated"]
type FallbackReason = Literal[
    "preset_reason", "no_consent", "ai_unavailable", "invalid_output"
]


class ReflectOutput(BaseModel):
    """The forced tool's input schema for the ``reflect`` task."""

    model_config = ConfigDict(extra="forbid")

    span: str
    reflection: str
    question: str


@dataclass(frozen=True)
class ReflectionText:
    text: str
    question: str
    span: str | None


@dataclass(frozen=True)
class ReflectionResult:
    reflection: ReflectionText | None
    mode: ReflectionMode
    fallback_reason: FallbackReason | None


def check_reflection(
    reason: str, output: ReflectOutput, recommendation_filter: RecommendationFilter
) -> ReflectionText | None:
    """F2 code checks in order; ``None`` means ``invalid_output``.

    The filter's ``person_labels`` group covers check 4 (labels about the person).
    """
    span = locate(reason, output.span)
    reflection, question = output.reflection.strip(), output.question.strip()
    if span is None:
        return None
    if not reflection or len(reflection) > MAX_REFLECTION_CHARS:
        return None
    if len(question) > MAX_QUESTION_CHARS or not question.endswith("?"):
        return None
    if recommendation_filter.rejects(reflection) or recommendation_filter.rejects(
        question
    ):
        return None
    return ReflectionText(reflection, question, span)


def story(item: Scenario | BaseEvent) -> str:
    """The situation as the user read it before deciding (no outcome for events)."""
    if isinstance(item, BaseEvent):
        return "\n".join(sentence.text for sentence in item.context)
    return "\n".join(entry.text for entry in item.setup)


def _curated(
    scenario: Scenario | BaseEvent,
    choice: Choice | EventChoice,
    preset_id: str | None,
    why: FallbackReason,
) -> ReflectionResult:
    if isinstance(scenario, BaseEvent):
        entry = scenario.curated_reflection(choice, preset_id)
    else:
        assert choice != "buy"
        entry = scenario.curated_reflection(choice, preset_id)
    return ReflectionResult(
        ReflectionText(entry.reflection, entry.question, None), "curated", why
    )


def _preset(entry: Reflection, lead: str) -> ReflectionResult:
    """A preset reason with an authored reflection needs no AI (F2): a fixed lead
    for the choice, then the reflection written for that reason."""
    text = ReflectionText(f"{lead} {entry.reflection}", entry.question, None)
    return ReflectionResult(text, "curated", "preset_reason")


async def reflect(
    *,
    scenario: Scenario | BaseEvent,
    choice: Choice | EventChoice,
    allocation_pct: Decimal,
    preset_id: str | None,
    reason: str | None,
    ai_consent: bool,
    session_id: str,
    llm: LanguageModel,
    prompt: Prompt,
    recommendation_filter: RecommendationFilter,
    choice_leads: Mapping[str, str],
) -> ReflectionResult:
    """``reason`` is the preset text or the trimmed custom text, or ``None``."""
    if reason is None:
        return ReflectionResult(None, "none", None)
    if preset_id is not None and preset_id in scenario.curated.by_reason:
        return _preset(scenario.curated.by_reason[preset_id], choice_leads[choice])
    if not ai_consent:
        return _curated(scenario, choice, preset_id, "no_consent")
    user = prompt.render(
        title=scenario.title,
        setup=story(scenario),
        choice=choice,
        allocation_pct=allocation_pct,
        reason=reason,
    )
    try:
        generation = await llm.generate(
            "reflect", prompt.system, user, ReflectOutput, reflection_session=session_id
        )
    except LlmInvalidOutput:  # schema failure after the one retry
        return _curated(scenario, choice, preset_id, "invalid_output")
    except LlmUnavailable:
        return _curated(scenario, choice, preset_id, "ai_unavailable")
    except ApiError as error:
        # Kill switch or daily cap (503 busy) and the reflection quota (429).
        if error.status in {429, 503}:
            return _curated(scenario, choice, preset_id, "ai_unavailable")
        raise
    checked = check_reflection(reason, generation.value, recommendation_filter)
    if checked is None:
        return _curated(scenario, choice, preset_id, "invalid_output")
    return ReflectionResult(checked, "ai", None)
