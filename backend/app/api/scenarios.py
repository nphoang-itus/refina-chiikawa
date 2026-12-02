"""GET /api/scenarios (F2 “API”): both scenarios without ``curated``, budget rules."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..config import Config
from ..practice.scenarios import EvidenceItem, Reason, Scenario, SetupItem, Transfer
from ..session import ensure_session

router = APIRouter(prefix="/api")


class ReturnsOut(BaseModel):
    favourable_bp: int
    adverse_bp: int


class ScenarioOut(BaseModel):
    id: str
    title: str
    label: str
    setup: list[SetupItem]
    evidence: list[EvidenceItem]
    returns: ReturnsOut
    reasons: list[Reason]
    transfer: Transfer

    @classmethod
    def of(cls, scenario: Scenario) -> "ScenarioOut":
        return cls(
            id=scenario.id,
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


class ScenariosResponse(BaseModel):
    scenarios: list[ScenarioOut]
    budget: BudgetRules


@router.get("/scenarios")
async def list_scenarios(request: Request, response: Response) -> ScenariosResponse:
    await ensure_session(request, response)
    config: Config = request.state.config
    scenarios: dict[str, Scenario] = request.state.scenarios
    practice = config.app.practice
    return ScenariosResponse(
        scenarios=[ScenarioOut.of(scenarios[key]) for key in sorted(scenarios)],
        budget=BudgetRules(
            presets_vnd=practice.budget_presets,
            default_vnd=practice.budget_default,
            min_vnd=practice.budget_min,
            max_vnd=practice.budget_max,
        ),
    )
