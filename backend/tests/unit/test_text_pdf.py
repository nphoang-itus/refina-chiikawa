import asyncio
from datetime import date
from pathlib import Path

import pytest

from app.config import PdfConfig
from app.text.pdf import (
    PdfText,
    PdfUnreadable,
    UnreadableReason,
    extract_pdf,
    extract_pdf_async,
    is_pdf,
    join_lines,
    valid_char_ratio,
)
from app.text.sentences import split_sentences

FIXTURES = Path(__file__).parents[1] / "fixtures" / "pdf"
LIMITS = PdfConfig(max_pages=20, max_bytes=10_485_760, min_valid_char_ratio=0.95)


def read(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_text_pdf_sentences_and_date() -> None:
    result = extract_pdf(read("text.pdf"), LIMITS)
    assert isinstance(result, PdfText)
    assert result.date == date(2026, 7, 2)
    assert [s.text for s in split_sentences(result.text)] == [
        "THÔNG BÁO TRẢ CỔ TỨC",
        "Công ty Cổ phần Ví Dụ Xanh (fixture hư cấu) thông báo trả cổ tức năm 2025 "
        + "với tỷ lệ 12%/cổ phiếu, tương đương tổng số tiền dự kiến "
        + "36.000.000.000 đồng.",
        "Ngày đăng ký cuối cùng là 10/07/2026.",
        "Ngày thanh toán: 24/07/2026.",
        "1. Địa điểm: trụ sở công ty tại TP.HCM.",
        "2. Giấy tờ: căn cước công dân.",
        "Hội đồng quản trị chịu trách nhiệm về nội dung thông báo này.",
    ]


def test_page_limit_reads_only_the_first_pages() -> None:
    result = extract_pdf(read("text.pdf"), LIMITS.model_copy(update={"max_pages": 1}))
    assert isinstance(result, PdfText)
    assert "Hội đồng quản trị" not in result.text


@pytest.mark.parametrize(
    ("name", "reason"),
    [("scanned.pdf", "no_text_layer"), ("legacy_font.pdf", "legacy_font")],
)
def test_unreadable_fixtures(name: str, reason: UnreadableReason) -> None:
    assert extract_pdf(read(name), LIMITS) == PdfUnreadable(reason)


def test_size_limit_and_invalid_bytes() -> None:
    content = read("text.pdf")
    limits = LIMITS.model_copy(update={"max_bytes": len(content) - 1})
    assert extract_pdf(content, limits) == PdfUnreadable("too_large")
    assert extract_pdf(b"%PDF-1.4 broken", LIMITS) == PdfUnreadable("invalid")


def test_is_pdf_uses_the_body_not_the_content_type() -> None:
    assert is_pdf(read("text.pdf"))
    assert not is_pdf(b"<html>%PDF-</html>")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "Tổng số tiền\r\nlà 36.000.\r\n000.000 đồng.",
            "Tổng số tiền là 36.000.000.000 đồng.",
        ),
        ("Điều 1.\r\n2. Mục hai", "Điều 1.\n2. Mục hai"),
        ("Điều 1.\r\n100 cổ phiếu", "Điều 1.\n100 cổ phiếu"),
        ("Mục 2.\r\n1.000 cổ phiếu", "Mục 2.\n1.000 cổ phiếu"),
        ("tổng 36.\r\n000.000.000 đồng", "tổng 36.000.000.000 đồng"),
        ("Hết câu.\r\nCâu mới", "Hết câu.\nCâu mới"),
        ("số 01/2024/NQ￾ĐHĐCĐ và kinh ng￾hiệm", "số 01/2024/NQ-ĐHĐCĐ và kinh nghiệm"),
    ],
)
def test_join_lines(text: str, expected: str) -> None:
    assert join_lines(text) == expected


def test_valid_char_ratio() -> None:
    assert valid_char_ratio("Cổ tức bằng tiền: 1.000 đồng (10%).") == 1.0
    assert valid_char_ratio("Cæ tøc b»ng tiÒn") < 0.95
    assert valid_char_ratio("") == 0.0


def test_async_wrapper() -> None:
    result = asyncio.run(extract_pdf_async(read("scanned.pdf"), LIMITS))
    assert result == PdfUnreadable("no_text_layer")


def test_concurrent_reads_do_not_crash_pdfium() -> None:
    """Without the lock this segfaults the interpreter within a few rounds."""
    content = read("text.pdf")

    async def rounds() -> set[type]:
        found: set[type] = set()
        for _ in range(60):
            results = await asyncio.gather(
                *(extract_pdf_async(content, LIMITS) for _ in range(5))
            )
            found.update(type(result) for result in results)
        return found

    assert asyncio.run(rounds()) == {PdfText}
