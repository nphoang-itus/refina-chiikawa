"""GET /api/scenarios (F2 “API”): scenarios in path order without ``curated``, budget rules."""

from typing import Self

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..config import Config
from ..practice.reflect import MAX_REASON_CHARS
from ..practice.scenarios import EvidenceItem, Reason, Scenario, SetupItem, Transfer
from ..session import ensure_session

router = APIRouter(prefix="/api")


class ReturnsOut(BaseModel):
    favourable_bp: int
    adverse_bp: int


class ScenarioOut(BaseModel):
    id: str
    order: int
    topic: str
    title: str
    label: str
    setup: list[SetupItem]
    evidence: list[EvidenceItem]
    returns: ReturnsOut
    reasons: list[Reason]
    transfer: Transfer | None

    @classmethod
    def of(cls, scenario: Scenario) -> Self:
        return cls(
            id=scenario.id,
            order=scenario.order,
            topic=scenario.topic,
            title=scenario.title,
            label=scenario.label,
            setup=scenario.setup,
            evidence=scenario.evidence,
            returns=ReturnsOut(
                favourable_bp=scenario.returns.favourable_bp,
                adverse_bp=scenario.returns.adverse_bp,
            ),
            reasons=scenario.reasons,
            transfer=scenario.transfer,
        )


class BudgetRules(BaseModel):
    presets_vnd: list[int]
    default_vnd: int
    min_vnd: int
    max_vnd: int


class ClientRules(BaseModel):
    """Config the page needs (F2, F3): input bounds and run polling."""

    text_min_chars: int
    text_max_chars: int
    reason_max_chars: int
    poll_interval_s: float
    still_running_after_s: float


class ScenariosResponse(BaseModel):
    scenarios: list[ScenarioOut]
    budget: BudgetRules
    client: ClientRules


@router.get("/scenarios")
async def list_scenarios(request: Request, response: Response) -> ScenariosResponse:
    await ensure_session(request, response)
    config: Config = request.state.config
    scenarios: dict[str, Scenario] = request.state.scenarios
    practice, review = config.app.practice, config.app.review
    return ScenariosResponse(
        scenarios=[ScenarioOut.of(scenario) for scenario in scenarios.values()],
        budget=BudgetRules(
            presets_vnd=practice.budget_presets,
            default_vnd=practice.budget_default,
            min_vnd=practice.budget_min,
            max_vnd=practice.budget_max,
        ),
        client=ClientRules(
            text_min_chars=review.min_chars,
            text_max_chars=review.max_chars,
            reason_max_chars=MAX_REASON_CHARS,
            poll_interval_s=review.poll_interval_s,
            still_running_after_s=review.deadline_s
            + review.poll_give_up_after_deadline_s,
        ),
    )
