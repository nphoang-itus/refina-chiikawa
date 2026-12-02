"""Quiz question choice and grading (F9 “Quiz”). No AI is involved."""

from collections.abc import Sequence

from ..config import LearningConfig
from .mastery import Level
from .progress import Answer
from .topics import QuizQuestion, Topic


def _pick(topic: Topic, history: Sequence[Answer], count: int) -> list[QuizQuestion]:
    """Unanswered questions first (bank order), then the oldest answered."""
    last: dict[str, str] = {}
    for answer in history:
        if answer.topic_id == topic.id:
            last[answer.question_id] = answer.created_at
    ranked = sorted(
        enumerate(topic.questions),
        key=lambda item: (item[1].id in last, last.get(item[1].id, ""), item[0]),
    )
    return [question for _, question in ranked[:count]]


def _weakest_other(
    topic_id: str,
    topics: dict[str, Topic],
    history: Sequence[Answer],
    mastery: dict[str, Level],
    config: LearningConfig,
) -> Topic | None:
    candidates = [
        other
        for other, value in mastery.items()
        if other != topic_id and value == "learning" and other in topics
    ]
    if not candidates:
        return None

    def recent_correct(other: str) -> tuple[int, str, str]:
        results = [a for a in history if a.topic_id == other]
        recent = results[-config.mastery_window :]
        return (sum(a.correct for a in recent), results[-1].created_at, other)

    return topics[min(candidates, key=recent_correct)]


def choose(
    topic: Topic,
    topics: dict[str, Topic],
    history: Sequence[Answer],
    mastery: dict[str, Level],
    config: LearningConfig,
) -> list[tuple[Topic, QuizQuestion]]:
    total = config.quiz_questions
    own = max(total - 1, 1)
    weakest = _weakest_other(topic.id, topics, history, mastery, config)
    if weakest is None or total == 1:
        return [(topic, q) for q in _pick(topic, history, total)]
    chosen = [(topic, q) for q in _pick(topic, history, own)]
    chosen += [(weakest, q) for q in _pick(weakest, history, total - own)]
    return chosen
