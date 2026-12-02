import shutil
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import DEFAULT_SCENARIO_DIR, create_app
from app.practice.scenarios import ContentError
from app.session import COOKIE_NAME
from app.settings import Settings

ORIGIN = "https://finmirror.example"


def make_app(tmp_path: Path, scenario_dir: Path = DEFAULT_SCENARIO_DIR) -> TestClient:
    app = create_app(
        settings=Settings(
            environment="production", public_origin=ORIGIN, db_path=tmp_path / "t.db"
        ),
        frontend_dir=tmp_path / "dist",
        scenario_dir=scenario_dir,
    )
    return TestClient(app, base_url=ORIGIN)


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    with make_app(tmp_path) as test_client:
        yield test_client


def test_scenarios_without_curated_and_with_budget_rules(client: TestClient) -> None:
    response = client.get("/api/scenarios")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    body = response.json()
    assert [s["id"] for s in body["scenarios"]][:2] == ["scenario_a", "scenario_b"]
    assert [s["order"] for s in body["scenarios"]][:2] == [1, 2]
    assert "curated" not in response.text
    assert "by_reason" not in response.text
    first = body["scenarios"][0]
    assert first["returns"] == {"favourable_bp": 1000, "adverse_bp": -2000}
    assert first["label"] == "Tình huống hư cấu"
    assert {r["id"] for r in first["reasons"]} == {"r1", "r2", "r3", "r4"}
    assert first["topic"] == "topic_exclusive_tip"
    assert body["budget"] == {
        "presets_vnd": [500000, 2000000, 5000000],
        "default_vnd": 2000000,
        "min_vnd": 100000,
        "max_vnd": 100000000,
    }
    assert body["client"] == {
        "text_min_chars": 20,
        "text_max_chars": 3000,
        "reason_max_chars": 1000,
        "poll_interval_s": 2.0,
        "still_running_after_s": 120.0,
    }


def test_scenarios_get_creates_one_session_and_keeps_it(
    client: TestClient, tmp_path: Path
) -> None:
    first = client.get("/api/scenarios")
    cookie = first.cookies.get(COOKIE_NAME)
    assert cookie is not None
    assert "set-cookie" not in client.get("/api/scenarios").headers
    with closing(sqlite3.connect(tmp_path / "t.db")) as connection:
        assert connection.execute("SELECT COUNT(*) FROM sessions").fetchone() == (1,)


def test_invalid_scenario_content_prevents_startup(tmp_path: Path) -> None:
    content = tmp_path / "scenarios"
    shutil.copytree(DEFAULT_SCENARIO_DIR, content)
    path = content / "scenario_b.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("adverse: -0.15", "adverse: 0.15"),
        encoding="utf-8",
    )
    with (
        pytest.raises(ContentError, match="scenario_b.yaml"),
        make_app(tmp_path, content),
    ):
        pytest.fail("Invalid content allowed startup")
