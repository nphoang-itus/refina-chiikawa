"""LLM task ``evidence``: output schema (F4 step 5).

The batched provider call and the sentence pre-filter are built with the adapter
(CHECKLIST P3.8, P6.5); validation of this output is in ``validate.py``.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Judgement(BaseModel):
    """One (fact, document) pair as returned by the model."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str
    doc_id: str
    stance: Literal["supports", "refutes", "unrelated"]
    sentence_ids: list[int]
    same_entity: bool
    same_event: bool
    time_match: Literal["yes", "no", "unknown"]
    supersedes_doc_id: str | None


class EvidenceOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    judgements: list[Judgement]
