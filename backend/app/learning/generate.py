"""Check fictional scenario output against its authored inputs (F11)."""

import json
import logging
import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from pathlib import Path
from random import SystemRandom
from secrets import token_hex
from typing import Annotated, Literal

import yaml  # type: ignore[import-untyped]
from pydantic import Field, ValidationError

from ..config import ScenarioLimits
from ..guardrails.recommendation_filter import RecommendationFilter
from ..practice.scenarios import (
    ContentError,
    ContentModel,
    Curated,
    EvidenceItem,
    GeneratedScenario,
    Reason,
    Reflection,
    SetupItem,
    Text,
)
from ..prompts import Prompt
from ..providers.llm_bedrock import LanguageModel
from ..quotas import QuotaCharge
from ..text.spans import fold
from .habits import HabitNote
from .lesson import TICKER, codes, names_outside

CHECK_LOG = logging.getLogger("refina.requests")
from .mastery import Level
from .topics import Topic

CONTACT = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|www\.|mailto:|[^\s@]+@[^\s@]+|"
    r"[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}(?=$|[^\w-])|"
    r"(?<!\w)\+?\d(?:[ .()-]*\d){8,}(?!\w))",
    re.IGNORECASE | re.ASCII,
)
ISSUER_PREFIX = re.compile(r"^(?:tong )?cong ty (?:(?:co phan|cp) )?(?:tap doan )?")
ISSUER_SUFFIX = re.compile(r" +(?:- *)?(?:ctcp|cong ty (?:co phan|cp))$")


def event_issuer_names(name: str, ticker: str) -> tuple[str, ...]:
    """Block the reviewed legal name, its short form and the issuer's code."""
    short = ISSUER_PREFIX.sub("", fold(name))
    short = ISSUER_SUFFIX.sub("", short)
    return (name, short, ticker)


class NamesPool(ContentModel):
    companies: Annotated[list[Text], Field(min_length=1)]
    groups: Annotated[list[Text], Field(min_length=1)]
    people: Annotated[list[Text], Field(min_length=2)]

    def choose(self) -> tuple[str, str, str, str]:
        random = SystemRandom()
        first, second = random.sample(self.people, k=2)
        return random.choice(self.companies), random.choice(self.groups), first, second

    def all(self) -> list[str]:
        return self.companies + self.groups + self.people


def load_names(path: Path, real_names: Sequence[str]) -> NamesPool:
    try:
        names = NamesPool.model_validate(
            yaml.safe_load(path.read_text(encoding="utf-8"))
        )
    except (OSError, ValidationError, yaml.YAMLError):
        raise ContentError(f"{path.name}: invalid names pool") from None
    folded = [fold(name) for name in names.all()]
    if (
        len(folded) != len(set(folded))
        or any(TICKER.search(name) or CONTACT.search(name) for name in names.all())
        or any(contains_name(names.all(), name) for name in names_pattern(real_names))
    ):
        raise ContentError(f"{path.name}: names must be distinct, fictional and safe")
    return names


def names_pattern(names: Iterable[str]) -> tuple[re.Pattern[str], ...]:
    return tuple(
        re.compile(rf"(?<!\w){re.escape(name)}(?!\w)")
        for name in sorted({fold(name) for name in names} - {""})
    )


def contains_name(texts: Iterable[str], pattern: re.Pattern[str]) -> bool:
    return any(pattern.search(fold(text)) for text in texts)


class ScenarioEvidence(ContentModel):
    title: Text
    text: Text


class ScenarioReflections(ContentModel):
    wait: Reflection
    decline: Reflection
    allocate: Reflection


class ScenarioOutput(ContentModel):
    title: Text
    setup: list[SetupItem]
    evidence: list[ScenarioEvidence]
    reasons: list[Reason]
    curated: ScenarioReflections
    key_point_ids: list[str]


def select_topic(
    requested: str | None,
    mastery: Mapping[str, Level],
    last_answers: Mapping[str, str],
    first: str,
    allowed: Collection[str] | None = None,
) -> str:
    """F11 “Input chosen by code”: only topics of the authored lessons."""

    def eligible(topic: str) -> bool:
        return allowed is None or topic in allowed

    if (
        requested is not None
        and eligible(requested)
        and mastery.get(requested) == "learning"
    ):
        return requested
    learning = [
        topic
        for topic, value in mastery.items()
        if value == "learning" and eligible(topic)
    ]
    candidates = learning or [
        topic for topic in last_answers if topic in mastery and eligible(topic)
    ]
    return min(
        candidates,
        key=lambda topic: (last_answers.get(topic, ""), topic),
        default=first,
    )


QUOTES = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})


def restore_names(output: ScenarioOutput, names: Sequence[str]) -> ScenarioOutput:
    """Put back the given names where the model changed only their quote marks."""
    variants = {
        name.translate(QUOTES): name for name in names if name.translate(QUOTES) != name
    }
    if not variants:
        return output

    def fix(value: object) -> object:
        if isinstance(value, str):
            for variant, name in variants.items():
                value = value.replace(variant, name)
            return value
        if isinstance(value, list):
            return [fix(item) for item in value]
        if isinstance(value, dict):
            return {key: fix(item) for key, item in value.items()}
        return value

    return ScenarioOutput.model_validate(fix(output.model_dump()))


def check_output(
    output: ScenarioOutput,
    topic: Topic,
    names: tuple[str, str, str, str],
    blocked_names: Sequence[re.Pattern[str]],
    person_labels: Sequence[re.Pattern[str]],
    limits: ScenarioLimits,
    recommendation_filter: RecommendationFilter,
) -> str | None:
    """F11 checks in order; the code of the first failure, or None if all pass."""
    reflections = (output.curated.wait, output.curated.decline, output.curated.allocate)
    descriptions = [item.text for item in output.setup] + [
        item.text for item in output.evidence
    ]
    titles = [item.title for item in output.evidence]
    if len(output.title) > limits.title_max_chars:
        return "title_length"
    if not limits.setup_items[0] <= len(output.setup) <= limits.setup_items[1]:
        return "setup_count"
    if not limits.evidence_items[0] <= len(output.evidence) <= limits.evidence_items[1]:
        return "evidence_count"
    if any(len(text) > limits.item_max_chars for text in [*descriptions, *titles]):
        return "item_length"
    if sorted(reason.id for reason in output.reasons) != ["r1", "r2", "r3"]:
        return "reason_ids"
    if any(len(reason.text) > limits.reason_max_chars for reason in output.reasons):
        return "reason_length"
    if any(
        len(item.reflection) > limits.reflection_max_chars
        or len(item.question) > limits.question_max_chars
        for item in reflections
    ):
        return "reflection_length"
    authors = [item.author for item in output.setup]
    if any(author not in names[1:] for author in authors):
        return "author"
    points = set(output.key_point_ids)
    if len(points) < 2 or not points <= topic.key_point_ids:
        return "key_points"
    protected = [
        output.title,
        *(reason.text for reason in output.reasons),
        *(text for item in reflections for text in (item.reflection, item.question)),
    ]
    texts = [*protected, *descriptions, *titles, *authors]
    if any(codes(text) or CONTACT.search(text) for text in texts):
        return "code_or_contact"
    if any(contains_name(texts, pattern) for pattern in blocked_names):
        return "real_name"
    allowed = "\n".join(names)
    if any(names_outside(text, allowed) for text in texts):
        return "unknown_name"
    if any(recommendation_filter.rejects(text) for text in protected):
        return "recommendation"
    if any(contains_name(texts, pattern) for pattern in person_labels):
        return "person_label"
    return None


async def write_scenario(
    *,
    llm: LanguageModel,
    prompt: Prompt,
    quota: QuotaCharge,
    topic: Topic,
    habit: HabitNote | None,
    names: tuple[str, str, str, str],
    blocked_names: Sequence[re.Pattern[str]],
    real_names: Sequence[re.Pattern[str]],
    person_labels: Sequence[re.Pattern[str]],
    level: Literal["basic", "advanced"],
    limits: ScenarioLimits,
    recommendation_filter: RecommendationFilter,
    order: int,
) -> GeneratedScenario | None:
    notes = [] if habit is None else habit.points
    if any(
        contains_name([topic.title, *(k.text for k in topic.key_points), *notes], name)
        for name in real_names
    ):
        return None
    user = prompt.render(
        topic_title=topic.title,
        key_points="\n".join(f"{k.id}: {k.text}" for k in topic.key_points),
        key_point_ids=", ".join(k.id for k in topic.key_points),
        banned_phrases="\n".join(recommendation_filter.phrases),
        habit_note="\n".join(notes) or "-",
        company=names[0],
        group=names[1],
        people="\n".join(names[2:]),
        authors="\n".join(names[1:]),
        level=level,
        limits=limits.prompt_limits(),
    )
    # F11: one new attempt when the code checks fail; the quota is charged once.
    for attempt in range(2):
        result = await llm.generate(
            "scenario",
            prompt.system,
            user,
            ScenarioOutput,
            quota=quota if attempt == 0 else None,
        )
        output = restore_names(result.value, names)
        failure = check_output(
            output,
            topic,
            names,
            blocked_names,
            person_labels,
            limits,
            recommendation_filter,
        )
        if failure is None:
            break
        # The check code only: never the generated text (F6 “Logging”).
        CHECK_LOG.info(
            json.dumps(
                {"task": "scenario", "check_failed": failure, "attempt": attempt + 1}
            )
        )
    else:
        return None
    return GeneratedScenario(
        id="gen_" + token_hex(16),
        order=order,
        topic=topic.id,
        title=output.title,
        setup=output.setup,
        evidence=[
            EvidenceItem(
                label="generated.evidence_label", title=item.title, text=item.text
            )
            for item in output.evidence
        ],
        reasons=output.reasons,
        curated=Curated.model_validate(output.curated.model_dump()),
        returns=limits.returns,
        names=names,
    )
