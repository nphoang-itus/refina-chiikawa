from decimal import Decimal
from pathlib import Path


def test_historical_outcomes_match_shared_maths_table() -> None:
    import json

    from app.practice.maths import historical
    from app.practice.scenarios import BASIS_POINT

    table = Path(__file__).resolve().parents[3] / "shared" / "maths_cases.json"
    for row in json.loads(table.read_text())["historical_cases"]:
        result = historical(
            row["budget"], row["allocation"], row["return_bp"] * BASIS_POINT
        )
        assert result.allocation_pct == Decimal(str(row["allocation_pct"]))
        assert result.historical.allocated_vnd == row["allocated"]
        assert result.historical.total_vnd == row["total"]
