"""Log scan over the whole test run (F6 "Logging", "Secrets"; CHECKLIST P2.8, P3.10).

Every record written to the request log during the run must be one JSON object
with allowed fields only, and no record from any logger may carry Vietnamese
text: every input fixture (pasted messages, reasons, lesson and claim text) is
Vietnamese, so a leak of any of them shows up as a run of accented words.
"""

import json
import logging
import re

import pytest

REQUEST_LOGGER = "refina.requests"

# Field -> allowed JSON types. Strings are short codes, ids or paths, never text.
ALLOWED_FIELDS: dict[str, tuple[type, ...]] = {
    "request_id": (str,),
    "endpoint": (str, type(None)),
    "status": (int, type(None)),
    "timings_ms": (dict,),
    "error_code": (str, type(None)),
    "provider": (str,),
    "usage": (dict,),
    "task": (str,),
    "check_failed": (str,),
    "attempt": (int,),
}
CODE = re.compile(r"[a-z0-9_./{}-]{1,80}")
# Three or more words in a row with at least one Vietnamese-marked letter.
VIETNAMESE = re.compile(
    r"(?:\S+\s+){2,}\S*[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợ"
    r"ùúủũụưừứửữựỳýỷỹỵđ]",
    re.IGNORECASE,
)


class _Collector(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: list[tuple[str, str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - a broken record is itself a finding
            message = repr(record.msg)
        self.records.append((record.name, message))


_collector = _Collector()


def pytest_configure(config: pytest.Config) -> None:
    logging.getLogger().addHandler(_collector)
    # The request log does not propagate (app.main), so attach to it directly.
    logging.getLogger(REQUEST_LOGGER).addHandler(_collector)


def _request_log_problem(message: str) -> str | None:
    try:
        entry = json.loads(message)
    except json.JSONDecodeError:
        return "not JSON"
    if not isinstance(entry, dict):
        return "not an object"
    for key, value in entry.items():
        allowed = ALLOWED_FIELDS.get(key)
        if allowed is None:
            return f"field {key!r} is not allowed"
        if not isinstance(value, allowed) or isinstance(value, bool):
            return f"field {key!r} has type {type(value).__name__}"
        if isinstance(value, str) and not CODE.fullmatch(value):
            return f"field {key!r} is not a code"
        if isinstance(value, dict):
            for inner_key, inner in value.items():
                if not CODE.fullmatch(inner_key) or not isinstance(inner, int | float):
                    return f"field {key!r} has a non-numeric entry"
    return None


def log_problems(records: list[tuple[str, str]]) -> list[str]:
    problems: list[str] = []
    for name, message in records:
        if name == REQUEST_LOGGER:
            problem = _request_log_problem(message)
            if problem is not None:
                problems.append(f"{name}: {problem}")
        # JSON lines escape accents (\u1ea1), so scan the decoded form too.
        try:
            decoded = json.dumps(json.loads(message), ensure_ascii=False)
        except (json.JSONDecodeError, TypeError):
            decoded = message
        if VIETNAMESE.search(message) or VIETNAMESE.search(decoded):
            problems.append(f"{name}: Vietnamese text in a log record")
    return problems


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    logging.getLogger().removeHandler(_collector)
    logging.getLogger(REQUEST_LOGGER).removeHandler(_collector)
    if session.config.option.collectonly:
        return
    problems = log_problems(_collector.records)
    if problems:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        if reporter is not None:
            reporter.write_line("Log scan (F6) failed:", red=True)
            for problem in sorted(set(problems))[:20]:
                reporter.write_line(f"  {problem}", red=True)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


@pytest.fixture
def scanned_records() -> list[tuple[str, str]]:
    """The records collected so far in this run (for tests of the scan itself)."""
    return _collector.records
