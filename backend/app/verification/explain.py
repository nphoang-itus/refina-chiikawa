import re

from pydantic import BaseModel, ConfigDict

from ..guardrails.recommendation_filter import RecommendationFilter
from ..text.spans import fold
from .signals import Verdict

LABELS: dict[Verdict, str] = {
    "confirmed": "đã xác nhận",
    "refuted": "bị bác bỏ",
    "conflicting": "các nguồn mâu thuẫn",
    "not_enough_evidence": "chưa đủ bằng chứng",
}
MAX_EXPLANATION_CHARS = 400


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact_id: str
    explanation: str


class ExplainOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanations: list[Explanation]


def check_explanations(
    output: ExplainOutput, verdicts: dict[str, Verdict], guard: RecommendationFilter
) -> dict[str, str]:
    kept: dict[str, str] = {}
    for item in output.explanations:
        value = verdicts.get(item.fact_id)
        text = item.explanation.strip()
        if (
            value is None
            or not 0 < len(text) <= MAX_EXPLANATION_CHARS
            or guard.rejects(text)
        ):
            continue
        normalized = fold(text)
        if all(
            value == other
            or re.search(r"(?<!\w)" + re.escape(fold(label)) + r"(?!\w)", normalized)
            is None
            for other, label in LABELS.items()
        ):
            kept.setdefault(item.fact_id, text)
    return kept
