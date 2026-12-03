import copy
import json
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import load_config
from app.guardrails.recommendation_filter import RecommendationFilter
from app.learning.path import check_path
from app.practice.maths import consequences, preset_allocation
from app.practice.scenarios import (
    BASIS_POINT,
    CHOICES,
    ContentError,
    Returns,
    Scenario,
    check_filtered_texts,
    load_scenarios,
)
from app.settings import BACKEND_DIR

CONTENT_DIR = BACKEND_DIR / "content" / "scenarios"
MATHS_CASES = BACKEND_DIR.parent / "shared" / "maths_cases.json"


def raw(name: str = "scenario_a") -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load((CONTENT_DIR / f"{name}.yaml").read_text())
    return data


def test_scenarios_load_in_path_order_and_pass_content_checks() -> None:
    scenarios = load_scenarios(CONTENT_DIR)
    assert list(scenarios)[:2] == ["scenario_a", "scenario_b"]
    assert [s.order for s in scenarios.values()] == list(range(1, len(scenarios) + 1))
    assert len({s.topic for s in scenarios.values()}) == len(scenarios)
    for scenario in scenarios.values():
        assert scenario.returns.favourable > 0 > scenario.returns.adverse
        assert scenario.returns.favourable % BASIS_POINT == 0
        for choice in CHOICES:
            assert scenario.curated.for_choice(choice).question.endswith("?")
        assert set(scenario.curated.by_reason) <= {r.id for r in scenario.reasons}


FILTER = RecommendationFilter(load_config(BACKEND_DIR / "config").filter)


def test_content_passes_the_recommendation_filter() -> None:
    check_filtered_texts(load_scenarios(CONTENT_DIR), FILTER.rejects)


@pytest.mark.parametrize(
    "path",
    [
        ["curated", "allocate", "reflection"],
        ["curated", "by_reason", "r1", "question"],
        ["reasons", 0, "text"],
    ],
)
def test_filter_check_rejects_advice_in_filtered_text(
    tmp_path: Path, path: list[str | int]
) -> None:
    data = mutate(path, "Bạn nên mua ngay, cổ phiếu này an toàn?")
    write(tmp_path, "scenario_a", data)
    write(tmp_path, "scenario_b", raw("scenario_b"))
    with pytest.raises(ContentError, match="scenario_a"):
        check_filtered_texts(load_scenarios(tmp_path), FILTER.rejects)


def test_setup_and_evidence_are_exempt_from_the_filter(tmp_path: Path) -> None:
    data = mutate(["setup", 0, "text"], "Nên mua ngay, lãi chắc chắn!")
    write(tmp_path, "scenario_a", data)
    write(tmp_path, "scenario_b", raw("scenario_b"))
    check_filtered_texts(load_scenarios(tmp_path), FILTER.rejects)


def test_scenarios_are_different_situations() -> None:
    scenarios = load_scenarios(CONTENT_DIR)
    a, b = scenarios["scenario_a"], scenarios["scenario_b"]
    assert a.title != b.title
    assert a.returns != b.returns
    assert {r.text for r in a.reasons}.isdisjoint({r.text for r in b.reasons})


def mutate(path: list[str | int], value: object) -> dict[str, Any]:
    data = copy.deepcopy(raw())
    target: Any = data
    for key in path[:-1]:
        target = target[key]
    if value is DELETE:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


DELETE = object()


@pytest.mark.parametrize(
    ("path", "value", "problem"),
    [
        (["returns", "favourable"], 0.10005, "whole basis points"),
        (["returns", "favourable"], -0.1, "favourable > 0 > adverse"),
        (["returns", "adverse"], 0.05, "favourable > 0 > adverse"),
        (["curated", "decline"], DELETE, "decline"),
        (["curated", "by_reason", "r9"], {"reflection": "x", "question": "y?"}, "r9"),
        (["curated", "wait", "question"], "Không có dấu hỏi", "pattern"),
        (["order"], 0, "order"),
        (["topic"], "exclusive", "pattern"),
        (["label"], "Tình huống", "pattern"),
        (["evidence", 0, "label"], "Tài liệu", "pattern"),
        (["reasons", 1, "id"], "r1", "unique"),
        (["setup", 0, "kind"], "news", "kind"),
        (["extra_field"], "x", "extra"),
    ],
)
def test_content_check_rejects(
    path: list[str | int], value: object, problem: str
) -> None:
    with pytest.raises(ValueError, match=problem):
        Scenario.model_validate(mutate(path, value))


def write(directory: Path, name: str, data: dict[str, Any]) -> None:
    (directory / f"{name}.yaml").write_text(yaml.safe_dump(data, allow_unicode=True))


def test_loader_requires_two_scenarios_with_matching_file_names(tmp_path: Path) -> None:
    write(tmp_path, "scenario_a", raw("scenario_a"))
    with pytest.raises(ContentError, match="at least two scenarios"):
        load_scenarios(tmp_path)
    write(tmp_path, "scenario_c", raw("scenario_b"))
    with pytest.raises(ContentError, match="must match the file name"):
        load_scenarios(tmp_path)


def test_loader_requires_consecutive_order(tmp_path: Path) -> None:
    write(tmp_path, "scenario_a", raw("scenario_a"))
    write(tmp_path, "scenario_b", {**raw("scenario_b"), "order": 3})
    with pytest.raises(ContentError, match="order"):
        check_path(load_scenarios(tmp_path), {})


def test_loader_reports_the_file_and_field(tmp_path: Path) -> None:
    write(tmp_path, "scenario_a", mutate(["returns", "adverse"], 0.05))
    write(tmp_path, "scenario_b", raw("scenario_b"))
    with pytest.raises(ContentError, match=r"scenario_a\.yaml: returns"):
        load_scenarios(tmp_path)


def test_curated_selection_prefers_the_reason() -> None:
    scenario = load_scenarios(CONTENT_DIR)["scenario_a"]
    assert (
        scenario.curated_reflection("allocate", "r1")
        == scenario.curated.by_reason["r1"]
    )
    assert scenario.curated_reflection("allocate", None) == scenario.curated.allocate
    assert scenario.curated_reflection("wait", "r404") == scenario.curated.wait


CASES = json.loads(MATHS_CASES.read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize(
    "case", CASES, ids=lambda c: f"{c['budget']}-{c['allocation']}"
)
def test_shared_maths_table(case: dict[str, Any]) -> None:
    returns = Returns(
        favourable=Decimal(case["favourable_bp"]) * BASIS_POINT,
        adverse=Decimal(case["adverse_bp"]) * BASIS_POINT,
    )
    allocation = (
        preset_allocation(case["budget"], case["allocation_preset_pct"])
        if "allocation_preset_pct" in case
        else case["allocation"]
    )
    assert allocation == case["allocation"]
    result = consequences(case["budget"], allocation, returns)
    assert result.allocation_pct == Decimal(str(case["allocation_pct"]))
    assert result.favourable.allocated_vnd == case["favourable_allocated"]
    assert result.favourable.total_vnd == case["favourable_total"]
    assert result.adverse.allocated_vnd == case["adverse_allocated"]
    assert result.adverse.total_vnd == case["adverse_total"]


def test_presets_and_bounds() -> None:
    assert preset_allocation(2_000_000, 100) == 2_000_000
    assert preset_allocation(100_003, 25) == 25_000
    returns = Returns(favourable=Decimal("0.1"), adverse=Decimal("-0.2"))
    for budget, allocation in ((0, 0), (100, 101), (100, -1)):
        with pytest.raises(ValueError):
            consequences(budget, allocation, returns)
