"""Versioned prompt files (``prompts/<task>.v<n>.md``, see ``prompts/README.md``)."""

from dataclasses import dataclass
from pathlib import Path

from .settings import BACKEND_DIR

PROMPT_DIR = BACKEND_DIR / "prompts"
SYSTEM = "## System"
USER = "## User"


@dataclass(frozen=True)
class Prompt:
    task: str
    version: int
    system: str
    user: str

    @property
    def name(self) -> str:
        return f"{self.task}.v{self.version}"

    def render(self, **values: object) -> str:
        """Fill the user template; values are inserted verbatim, never re-parsed."""
        return self.user.format(**values)


def load_prompt(task: str, version: int = 1, directory: Path = PROMPT_DIR) -> Prompt:
    text = (directory / f"{task}.v{version}.md").read_text(encoding="utf-8")
    head, system_mark, rest = text.partition(SYSTEM)
    system, user_mark, user = rest.partition(USER)
    if not system_mark or not user_mark or head.strip():
        raise ValueError(f"{task}.v{version} must have '{SYSTEM}' then '{USER}'")
    return Prompt(task, version, system.strip(), user.strip())
