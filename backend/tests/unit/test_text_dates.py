from datetime import UTC, date, datetime

import pytest

from app.text.dates import (
    date_from_meta,
    date_from_pdf,
    date_from_text,
    display_vietnam,
    document_date,
    today_vietnam,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ngày đăng ký cuối cùng: 10/07/2026.", date(2026, 7, 10)),
        ("Hà Nội, 9-9-2026", date(2026, 9, 9)),
        ("Cập nhật 2026-10-21 08:00", date(2026, 10, 21)),
        ("Hà Nội, ngày 5  tháng 6 năm 2026", date(2026, 6, 5)),
        ("NGÀY 05 THÁNG 06 NĂM 2026", date(2026, 6, 5)),
        ("Số 31/02/2026 không hợp lệ, ngày 1/3/2026 hợp lệ", date(2026, 3, 1)),
        ("Vốn 1.000.000 đồng, mã 123/45/67890", None),
        ("Không có ngày", None),
    ],
)
def test_date_from_text(text: str, expected: date | None) -> None:
    assert date_from_text(text) == expected


def test_meta_iso_datetime_is_converted_to_vietnam_date() -> None:
    assert date_from_meta("2026-07-09T20:30:00Z") == date(2026, 7, 10)
    assert date_from_meta("2026-07-09") == date(2026, 7, 9)
    assert date_from_meta("09/07/2026") == date(2026, 7, 9)
    assert date_from_meta("không rõ") is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("D:20260709153000+07'00'", date(2026, 7, 9)),
        ("D:20260709200000Z", date(2026, 7, 10)),
        ("D:20260709200000-05'00'", date(2026, 7, 10)),
        ("D:20260709", date(2026, 7, 9)),
        ("D:20261340", None),
        ("2026", None),
        (None, None),
    ],
)
def test_date_from_pdf(value: str | None, expected: date | None) -> None:
    assert date_from_pdf(value) == expected


def test_document_date_order() -> None:
    text = "Ngày 01/01/2026"
    assert document_date(["", "2026-05-02"], "D:20260303", text) == date(2026, 5, 2)
    assert document_date([None], "D:20260303", text) == date(2026, 3, 3)
    assert document_date([], None, text) == date(2026, 1, 1)
    assert document_date([], None, "") is None


def test_vietnam_time_helpers() -> None:
    moment = datetime(2026, 12, 1, 18, 5, tzinfo=UTC)
    assert display_vietnam(moment) == "01:05 02/12/2026"
    assert today_vietnam(moment) == date(2026, 12, 2)
    with pytest.raises(ValueError):
        display_vietnam(datetime(2026, 12, 1, 18, 5))
