"""Read and update unreviewed event files used by the build tools."""

from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import yaml  # type: ignore[import-untyped]


def read_draft(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError("expected an event draft mapping")
    return value


def require_unreviewed(draft: dict[str, Any]) -> None:
    if draft.get("reviewed") is not False:
        raise ValueError("the event must be an unreviewed draft")


def write_draft(path: Path, draft: dict[str, Any]) -> None:
    text = yaml.safe_dump(draft, allow_unicode=True, sort_keys=False)
    scratch: Path | None = None
    try:
        with NamedTemporaryFile(
            dir=path.parent, mode="w", encoding="utf-8", delete=False
        ) as handle:
            scratch = Path(handle.name)
            handle.write(text)
        scratch.replace(path)
    finally:
        if scratch is not None:
            scratch.unlink(missing_ok=True)
