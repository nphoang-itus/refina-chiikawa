"""Fictional lessons through the API (F9 path, F10 “Fictional events”, P15.9)."""

import shutil
from collections.abc import Iterator
from itertools import count
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings

ORIGIN = "https://refina.example"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "events"
KEYS = count()


def site(tmp_path: Path, form: str) -> Iterator[TestClient]:
    library = tmp_path / "events"
    shutil.copytree(FIXTURES / "library", library)
    draft = yaml.safe_load((FIXTURES / "fictional" / "event_fiction.yaml").read_text())
    draft["form"] = form
    (library / "event_fiction.yaml").write_text(
        yaml.safe_dump(draft, allow_unicode=True)
    )
    app = create_app(
        settings=Settings(
            environment="production", public_origin=ORIGIN, db_path=tmp_path / "t.db"
        ),
        frontend_dir=tmp_path / "dist",
        event_dir=library,
    )
    with TestClient(app, base_url=ORIGIN) as client:
        assert client.get("/api/scenarios").status_code == 200
        yield client


@pytest.fixture
def watching(tmp_path: Path) -> Iterator[TestClient]:
    yield from site(tmp_path, "watch")


@pytest.fixture
def simple(tmp_path: Path) -> Iterator[TestClient]:
    yield from site(tmp_path, "simple")


def post(client: TestClient, path: str, **changes: Any) -> Any:
    body: dict[str, Any] = {
        "scenario_id": "event_fiction",
        "choice": "wait",
        "virtual_budget_vnd": 50_000_000,
        "ai_consent": False,
        **changes,
    }
    key = f"fiction-key-{next(KEYS):06d}"
    return client.post(
        path, json=body, headers={"Origin": ORIGIN, "Idempotency-Key": key}
    )


BUY = {"choice": "buy", "order": {"shares": 100, "buy": {"type": "ATO"}}}


def test_detail_is_labelled_and_the_real_list_leaves_it_out(
    watching: TestClient,
) -> None:
    listed = [event["id"] for event in watching.get("/api/events").json()]
    assert listed == ["event_fixture"]
    detail = watching.get("/api/events/event_fiction").json()
    assert (detail["fictional"], detail["form"], detail["stage"]) == (True, "watch", 2)
    assert detail["company"]["ticker"] == "BEMO"
    assert all(source["url"] is None for source in detail["sources"])
    assert detail["prices"]["source_url"] is None
    assert "curated" not in detail
    real = watching.get("/api/events/event_fixture").json()
    assert real["fictional"] is False and real["form"] is None
    assert real["sources"][0]["url"].startswith("https://")


def test_path_lists_beginner_lessons_of_both_kinds_in_order(
    watching: TestClient,
) -> None:
    path = watching.get("/api/path").json()
    assert [(item["id"], item["kind"], item["stage"]) for item in path["lessons"]] == [
        ("scenario_a", "scenario", 1),
        ("scenario_b", "scenario", 1),
        ("scenario_c", "scenario", 1),
        ("event_fiction", "event", 2),
    ]
    assert [event["id"] for event in path["events"]] == ["event_fixture"]
    for scenario in ("scenario_a", "scenario_b", "scenario_c"):
        done = post(
            watching,
            "/api/lessons",
            scenario_id=scenario,
            virtual_budget_vnd=2_000_000,
            allocation_vnd=0,
        )
        assert done.status_code == 200
    suggestion = watching.get("/api/path").json()["suggestion"]
    assert suggestion == {"kind": "lesson", "id": "event_fiction"}


def test_watch_lesson_refuses_buying_and_completes_by_waiting(
    watching: TestClient,
) -> None:
    for path in ("/api/practice", "/api/lessons"):
        refused = post(watching, path, **BUY)
        assert refused.status_code == 422
        assert refused.json()["error"]["code"] == "choice_unavailable"
    lesson = post(watching, "/api/lessons")
    assert lesson.status_code == 200
    assert lesson.json()["consequences"]["historical"]["cash_end"] == 50_000_000
    items = watching.get("/api/path").json()["lessons"]
    assert items[-1]["state"] == "done"
    saved = watching.get("/api/lessons").json()["lessons"]
    assert saved[0]["title"] == "Bài tập đọc giá (hư cấu)"


def test_a_buying_lesson_simulates_the_order(simple: TestClient) -> None:
    response = post(simple, "/api/practice", **BUY)
    assert response.status_code == 200
    historical = response.json()["consequences"]["historical"]
    assert historical["buy"]["filled"] and historical["buy"]["price_vnd"] == 20100
