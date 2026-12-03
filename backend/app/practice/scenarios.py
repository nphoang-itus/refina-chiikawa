"""Practice scenario content: loading and content checks (F2 “Scenario content”).

Startup fails on any content error, like configuration, including curated, reason
or transfer text that the recommendation filter rejects. Scenarios are the fictional
lessons of the learning path (F9): ``order`` is the path position, ``topic`` the main
topic. ``transfer`` is optional and only kept until the frontend drops it (P7.18).
"""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml  # type: ignore[import-untyped]
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Question = Annotated[Text, Field(pattern=r"\?$")]
Choice = Literal["wait", "decline", "allocate"]
CHOICES: tuple[Choice, ...] = ("wait", "decline", "allocate")
BASIS_POINT = Decimal("0.0001")


class ContentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SetupItem(ContentModel):
    kind: Literal["message", "post", "note"]
    author: Text
    text: Text


FICTIONAL = "hư cấu"
Labelled = Annotated[Text, Field(pattern=FICTIONAL)]


class EvidenceItem(ContentModel):
    label: Labelled | Literal["generated.evidence_label"]
    title: Text
    text: Text
    # Shown as a source card like a real event's (F2); the date is invented.
    kind: Literal["primary", "press"] | None = None
    published_at: date | None = None


class Returns(ContentModel):
    favourable: Decimal
    adverse: Decimal

    @field_validator("favourable", "adverse", mode="before")
    @classmethod
    def exact_decimal(cls, value: object) -> object:
        # YAML gives floats; their shortest repr is the authored value (0.1, -0.2).
        return Decimal(repr(value)) if isinstance(value, float) else value

    @model_validator(mode="after")
    def whole_basis_points(self) -> Self:
        for value in (self.favourable, self.adverse):
            if value % BASIS_POINT != 0:
                raise ValueError("returns must be whole basis points")
        if not self.favourable > 0 > self.adverse:
            raise ValueError("returns must satisfy favourable > 0 > adverse")
        if self.adverse <= -1:
            raise ValueError("the adverse return cannot lose more than the allocation")
        return self

    @property
    def favourable_bp(self) -> int:
        return int(self.favourable / BASIS_POINT)

    @property
    def adverse_bp(self) -> int:
        return int(self.adverse / BASIS_POINT)


class Reason(ContentModel):
    id: Annotated[str, Field(pattern=r"^r\d+$")]
    text: Text


class Reflection(ContentModel):
    reflection: Text
    question: Question


class Curated(ContentModel):
    wait: Reflection
    decline: Reflection
    allocate: Reflection
    by_reason: dict[str, Reflection] = Field(default_factory=dict)

    def for_choice(self, choice: Choice) -> Reflection:
        return {"wait": self.wait, "decline": self.decline, "allocate": self.allocate}[
            choice
        ]


class TransferOption(ContentModel):
    id: Annotated[str, Field(pattern=r"^t\d+$")]
    text: Text


class Transfer(ContentModel):
    prompt: Question
    options: Annotated[list[TransferOption], Field(min_length=1)]
    unknowns: Annotated[list[Text], Field(min_length=1)]


class Scenario(ContentModel):
    id: Annotated[str, Field(pattern=r"^scenario_[a-z]$")]
    order: Annotated[int, Field(ge=1)]
    # F9 stage; the default keeps generated scenarios stored without it readable.
    stage: Annotated[int, Field(ge=1, le=3)] = 1
    topic: Annotated[str, Field(pattern=r"^topic_[a-z0-9_]+$")]
    title: Text
    label: Labelled
    setup: Annotated[list[SetupItem], Field(min_length=1)]
    evidence: list[EvidenceItem]
    returns: Returns
    reasons: Annotated[list[Reason], Field(min_length=1)]
    curated: Curated
    transfer: Transfer | None = None

    @model_validator(mode="after")
    def consistent_ids(self) -> Self:
        reason_ids = [reason.id for reason in self.reasons]
        if len(set(reason_ids)) != len(reason_ids):
            raise ValueError("reason ids must be unique")
        unknown = set(self.curated.by_reason) - set(reason_ids)
        if unknown:
            raise ValueError(
                f"curated.by_reason has unknown reason ids {sorted(unknown)}"
            )
        if self.transfer is not None:
            option_ids = [option.id for option in self.transfer.options]
            if len(set(option_ids)) != len(option_ids):
                raise ValueError("transfer option ids must be unique")
        return self

    def reason(self, preset_id: str) -> Reason | None:
        return next((r for r in self.reasons if r.id == preset_id), None)

    def curated_reflection(self, choice: Choice, preset_id: str | None) -> Reflection:
        """``by_reason[preset_id]`` when it exists, otherwise the choice's entry."""
        if preset_id is not None and preset_id in self.curated.by_reason:
            return self.curated.by_reason[preset_id]
        return self.curated.for_choice(choice)

    def filtered_texts(self) -> list[str]:
        """Text that must pass the recommendation filter (``setup``/``evidence`` are
        exempt: scenario A must show scam wording)."""
        curated = [self.curated.wait, self.curated.decline, self.curated.allocate]
        curated += list(self.curated.by_reason.values())
        texts = [
            *(text for item in curated for text in (item.reflection, item.question)),
            *(reason.text for reason in self.reasons),
        ]
        if self.transfer is not None:
            texts += [
                self.transfer.prompt,
                *(option.text for option in self.transfer.options),
                *self.transfer.unknowns,
            ]
        return texts


class GeneratedScenario(Scenario):
    id: Annotated[str, Field(pattern=r"^gen_[a-f0-9]{32}$")]
    label: Literal["generated.label"] = "generated.label"
    names: tuple[str, str, str, str]


class ContentError(RuntimeError):
    pass


def check_filtered_texts(
    scenarios: dict[str, Scenario], rejects: Callable[[str], bool]
) -> None:
    """Refuse content whose curated, reason or transfer text the filter rejects."""
    for scenario in scenarios.values():
        if any(rejects(text) for text in scenario.filtered_texts()):
            raise ContentError(f"{scenario.id}: text fails the recommendation filter")


def load_scenarios(directory: Path) -> dict[str, Scenario]:
    """Load every ``*.yaml`` scenario in path order.

    Ids must match file names. ``order`` is checked with the fictional events by
    ``app.learning.path.check_path``.
    """
    scenarios: dict[str, Scenario] = {}
    for path in sorted(directory.glob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            scenario = Scenario.model_validate(data)
            if any(
                item.label == "generated.evidence_label" for item in scenario.evidence
            ):
                raise ContentError(
                    f"{path.name}: authored evidence must use its own label"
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
        if scenario.id != path.stem:
            raise ContentError(
                f"{path.name}: id {scenario.id!r} must match the file name"
            )
        scenarios[scenario.id] = scenario
    if len(scenarios) < 2:
        raise ContentError(f"expected at least two scenarios, found {len(scenarios)}")
    return dict(sorted(scenarios.items(), key=lambda item: item[1].order))
