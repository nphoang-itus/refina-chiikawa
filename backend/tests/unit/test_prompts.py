from pathlib import Path

import pytest

from app.prompts import load_prompt


@pytest.mark.parametrize("task", ["extract", "evidence", "explain", "reflect"])
def test_every_task_prompt_loads(task: str) -> None:
    prompt = load_prompt(task)
    assert prompt.name == f"{task}.v1"
    assert prompt.system and prompt.user
    assert "## " not in prompt.system


def test_values_are_inserted_verbatim() -> None:
    prompt = load_prompt("reflect")
    text = prompt.render(
        title="T", setup="S", choice="wait", allocation_pct=0, reason="{title} }{"
    )
    assert "{title} }{" in text


def test_a_prompt_without_sections_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "bad.v1.md").write_text("## User\nonly user\n")
    with pytest.raises(ValueError, match="System"):
        load_prompt("bad", directory=tmp_path)
