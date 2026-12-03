"""The run-wide log scan (tests/conftest.py) itself: P2.8, P3.10."""

import json

from conftest import log_problems


def entry(**fields: object) -> tuple[str, str]:
    return ("refina.requests", json.dumps(fields))


def test_allowed_request_log_lines_pass() -> None:
    assert (
        log_problems(
            [
                entry(
                    request_id="4e3a75f4022a41bd",
                    endpoint="/api/reviews/{report_id}",
                    status=200,
                    timings_ms={"request": 1.4},
                    error_code=None,
                ),
                entry(
                    provider="bedrock", usage={"input_tokens": 10, "output_tokens": 2}
                ),
                entry(
                    task="review",
                    timings_ms={"analysing": 3.0, "total": 9},
                    error_code=None,
                ),
                entry(task="scenario", check_failed="name_changed", attempt=1),
                ("httpx", "HTTP Request: POST https://api.tavily.com/search"),
            ]
        )
        == []
    )


def test_unknown_fields_text_and_vietnamese_are_reported() -> None:
    problems = log_problems(
        [
            entry(request_id="a", text="x"),
            entry(task="review", error_code="Bạn nên mua ngay"),
            entry(timings_ms={"request": "slow"}),
            ("refina.requests", "plain words"),
            ("botocore", "Tin nội bộ cho anh em: công ty sắp được mua lại"),
        ]
    )
    assert len(problems) == 6
    assert any("'text' is not allowed" in p for p in problems)
    assert any("not a code" in p for p in problems)
    assert any("non-numeric" in p for p in problems)
    assert any("not JSON" in p for p in problems)
    assert sum("Vietnamese" in p for p in problems) == 2
