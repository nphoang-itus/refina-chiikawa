"""Topic content (F9 “Topics”): key points, an authored lesson and a question bank."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Annotated, Self

import yaml  # type: ignore[import-untyped]
from pydantic import Field, ValidationError, model_validator

from ..config import LearningConfig
from ..practice.events import Source
from ..practice.scenarios import ContentError, ContentModel, Question, Scenario, Text

MIN_KEY_POINTS, MAX_KEY_POINTS = 3, 6


class KeyPoint(ContentModel):
    id: Annotated[str, Field(pattern=r"^k[0-9]+$")]
    text: Text
    # Order topics cite the trading rules they teach (F9 “Topics”).
    sources: Annotated[list[str], Field(default_factory=list)]


class Section(ContentModel):
    heading: Text
    body: Text


class Option(ContentModel):
    id: Annotated[str, Field(pattern=r"^[a-d]$")]
    text: Text
    correct: bool
    explanation: Text


class QuizQuestion(ContentModel):
    id: Annotated[str, Field(pattern=r"^q[0-9]+$")]
    text: Question
    options: Annotated[list[Option], Field(min_length=3, max_length=4)]

    @model_validator(mode="after")
    def one_correct(self) -> Self:
        if sum(option.correct for option in self.options) != 1:
            raise ValueError("exactly one option must be correct")
        if len({option.id for option in self.options}) != len(self.options):
            raise ValueError("option ids must be unique")
        return self

    @property
    def correct_option(self) -> Option:
        return next(option for option in self.options if option.correct)

    def option(self, option_id: str) -> Option | None:
        return next((o for o in self.options if o.id == option_id), None)


class Topic(ContentModel):
    id: Annotated[str, Field(pattern=r"^topic_[a-z0-9_]+$")]
    title: Text
    key_points: Annotated[
        list[KeyPoint], Field(min_length=MIN_KEY_POINTS, max_length=MAX_KEY_POINTS)
    ]
    lesson: Annotated[list[Section], Field(min_length=1)]
    questions: list[QuizQuestion]
    # Order topics only: the concept card question, outside the bank (F10).
    check: QuizQuestion | None = None
    sources: Annotated[list[Source], Field(default_factory=list)]

    @model_validator(mode="after")
    def unique_ids(self) -> Self:
        for name, ids in (
            ("key point", [k.id for k in self.key_points]),
            ("question", [q.id for q in self.questions]),
        ):
            if len(set(ids)) != len(ids):
                raise ValueError(f"{name} ids must be unique")
        source_ids = [source.id for source in self.sources]
        if len(set(source_ids)) != len(source_ids):
            raise ValueError("source ids must be unique")
        for point in self.key_points:
            unknown = set(point.sources) - set(source_ids)
            if unknown:
                raise ValueError(f"{point.id} cites unknown sources {sorted(unknown)}")
        if self.check is not None and self.question(self.check.id) is not None:
            raise ValueError("the check question must not be in the bank")
        return self

    @property
    def key_point_ids(self) -> frozenset[str]:
        return frozenset(point.id for point in self.key_points)

    def question(self, question_id: str) -> QuizQuestion | None:
        return next((q for q in self.questions if q.id == question_id), None)

    def texts(self) -> Iterator[str]:
        yield self.title
        yield from (point.text for point in self.key_points)
        for section in self.lesson:
            yield section.heading
            yield section.body
        for question in (*self.questions, *([self.check] if self.check else [])):
            yield question.text
            for option in question.options:
                yield option.text
                yield option.explanation


def load_topics(directory: Path, config: LearningConfig) -> dict[str, Topic]:
    topics: dict[str, Topic] = {}
    for path in sorted(directory.glob("*.yaml")):
        try:
            topic = Topic.model_validate(
                yaml.safe_load(path.read_text(encoding="utf-8"))
            )
        except (OSError, yaml.YAMLError) as error:
            raise ContentError(
                f"{path.name}: cannot read ({type(error).__name__})"
            ) from None
        except ValidationError as error:
            problems = "; ".join(
                f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}"
                for e in error.errors()
            )
            raise ContentError(f"{path.name}: {problems}") from None
        if topic.id != path.stem:
            raise ContentError(f"{path.name}: id {topic.id!r} must match the file name")
        if len(topic.questions) < config.min_questions_per_topic:
            raise ContentError(
                f"{path.name}: needs at least {config.min_questions_per_topic} questions"
            )
        topics[topic.id] = topic
    if not topics:
        raise ContentError("no topics found")
    return topics


def check_concepts(topics: dict[str, Topic], concepts: dict[str, str]) -> None:
    """Every concept card's topic exists and has a check question (F10)."""
    for concept, topic_id in concepts.items():
        topic = topics.get(topic_id)
        if topic is None:
            raise ContentError(f"concept {concept}: unknown topic {topic_id!r}")
        if topic.check is None:
            raise ContentError(f"concept {concept}: {topic_id} has no check question")


def check_topics(
    topics: dict[str, Topic],
    scenarios: dict[str, Scenario],
    rejects: Callable[[str], bool],
) -> None:
    """Every scenario's topic exists; all topic text passes the filter (F9)."""
    for scenario in scenarios.values():
        if scenario.topic not in topics:
            raise ContentError(f"{scenario.id}: unknown topic {scenario.topic!r}")
    for topic in topics.values():
        if any(rejects(text) for text in topic.texts()):
            raise ContentError(f"{topic.id}: text fails the recommendation filter")
