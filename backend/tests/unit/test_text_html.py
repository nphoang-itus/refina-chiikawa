import asyncio
from datetime import date
from pathlib import Path

import pytest

from app.config import load_config
from app.main import DEFAULT_CONFIG_DIR
from app.text.html import (
    PageText,
    decode_html,
    extract_html,
    extract_html_async,
    search_text_body,
)
from app.text.sentences import split_sentences

FIXTURES = Path(__file__).parents[1] / "fixtures" / "html"


def read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def page_of(html: str, content_xpath: str | None = None) -> PageText:
    page = extract_html(html, content_xpath)
    assert page is not None
    return page


VSDC_XPATH = next(
    source.content_xpath
    for source in load_config(DEFAULT_CONFIG_DIR).sources.sources
    if source.domain == "vsdc.vn"
)


def test_article_main_text_blocks_and_date() -> None:
    page = page_of(read("article.html"))
    sentences = [s.text for s in split_sentences(page.text)]
    assert page.date == date(2026, 7, 2)
    assert sentences == [
        "CTCP Ví Dụ Xanh: Trả cổ tức bằng tiền năm 2025",
        (
            "Công ty Cổ phần Ví Dụ Xanh (fixture hư cấu, mã XDX) thông báo trả cổ "
            "tức bằng tiền năm 2025."
        ),
        "Hội đồng quản trị đã thông qua phương án tại phiên họp ngày 20/06/2026.",
        "- Tỷ lệ thực hiện: 12%/cổ phiếu (1 cổ phiếu được nhận 1.200 đồng)",
        "- Ngày đăng ký cuối cùng: 10/07/2026",
        "- Ngày thanh toán: 24/07/2026",
        "Địa điểm thực hiện tại trụ sở công ty ở TP.HCM.",
        "Người sở hữu mang theo giấy tờ tùy thân.",
        "Nội dung Giá trị",
        "Tổng số tiền dự kiến chi trả 36.000.000.000 đồng",
        "Công ty chịu trách nhiệm về tính chính xác của thông tin công bố.",
        "Mọi thắc mắc xin liên hệ Ban Thư ký Công ty.",
    ]
    assert "Trang chủ" not in page.text
    assert "tracking" not in page.text


def test_lxml_fallback_when_trafilatura_finds_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("trafilatura.extract", lambda *a, **k: None)
    page = page_of(read("article.html"))
    lines = page.text.split("\n")
    assert "- Ngày đăng ký cuối cùng: 10/07/2026" in lines
    assert "Trang chủ" not in page.text
    assert "Bản quyền" not in page.text
    assert "tracking" not in page.text


def test_meta_date_order_and_text_date() -> None:
    page = page_of(read("minimal.html"))
    assert page.date == date(2026, 6, 5)
    assert page_of("").text == ""


def test_decode_html_charset_sources() -> None:
    body = "<p>Cổ tức</p>"
    assert decode_html(body.encode("utf-8")) == body
    latin = '<meta charset="windows-1252"><p>caf\xe9</p>'.encode("cp1252")
    assert decode_html(latin).endswith("café</p>")
    assert decode_html(body.encode("utf-8"), "no-such-charset") == body


RAW = (
    "Trang chủ\nTin tức\n"
    "Quyết định xử phạt hư cấu\n"
    "UBCKNN ban hành quyết định xử phạt hành chính đối với ông Nguyễn Văn Ví Dụ "
    "(fixture hư cấu) số tiền 100.000.000 đồng do vi phạm công bố thông tin ngày "
    "01/09/2026.\n"
    "Số hiệu văn bản\n42/QĐ-XPHC\nTin liên quan\nTiêu đề tin khác"
)


def test_search_text_body_cuts_at_markers() -> None:
    page = search_text_body(RAW, "Tin tức", "Số hiệu văn bản", 100)
    assert page is not None
    assert page.text.startswith("Quyết định xử phạt hư cấu\nUBCKNN")
    assert "Tin liên quan" not in page.text
    assert "Trang chủ" not in page.text
    assert page.date == date(2026, 9, 1)


@pytest.mark.parametrize(
    ("raw", "start", "end", "min_chars"),
    [
        (None, None, "Số hiệu văn bản", 10),
        ("", None, "Số hiệu văn bản", 10),
        (RAW, None, "Không có mốc", 10),
        (RAW, "Không có mốc", "Số hiệu văn bản", 10),
        (RAW, None, "Số hiệu văn bản", 10_000),
    ],
)
def test_search_text_body_unreadable(
    raw: str | None, start: str | None, end: str, min_chars: int
) -> None:
    assert search_text_body(raw, start, end, min_chars) is None


def test_async_wrapper_runs_off_loop() -> None:
    page = asyncio.run(extract_html_async(read("minimal.html")))
    assert page is not None
    assert page.text == "Thông báo ngắn\nNgày 05/06/2026"


def test_content_xpath_keeps_grid_and_drops_other_notices() -> None:
    html = read("notice_grid.html")
    page = page_of(html, VSDC_XPATH)
    sentences = [s.text for s in split_sentences(page.text)]
    assert sentences[:2] == [
        "XDX: Trả cổ tức bằng tiền năm 2025",
        "Cập nhật ngày 02/07/2026 - 11:19:05",
    ]
    assert sentences[5:7] == ["Ngày đăng ký cuối cùng:", "10/07/2026"]
    assert sentences[-1] == "- Ngày thanh toán: 24/07/2026"
    assert "Điều chỉnh thông tin" not in page.text
    assert "Tin khác" not in page.text
    assert page.date == date(2026, 7, 2)
    assert "Điều chỉnh thông tin" in page_of(html).text


@pytest.mark.parametrize(
    "html", ["<html><body><p>Trang đã đổi bố cục.</p></body></html>", ""]
)
def test_content_xpath_without_match_is_unreadable(html: str) -> None:
    assert extract_html(html, VSDC_XPATH) is None
    assert asyncio.run(extract_html_async(html, VSDC_XPATH)) is None


def test_xhtml_with_encoding_declaration() -> None:
    html = (
        '<?xml version="1.0" encoding="utf-8"?>\n<html><body><p>Cổ tức bằng tiền '
        "năm 2025 được chi trả theo tỷ lệ 10% cho cổ đông hiện hữu.</p></body></html>"
    )
    assert "Cổ tức bằng tiền" in page_of(html).text
    assert page_of(html, "//p").text.startswith("Cổ tức")


@pytest.mark.parametrize("xpath", ["//p[foo()]", "count(//p)", "//p/text()"])
def test_content_xpath_that_selects_no_elements_is_unreadable(xpath: str) -> None:
    assert (
        extract_html("<html><body><p>Một đoạn văn bản.</p></body></html>", xpath)
        is None
    )


def test_content_region_keeps_its_own_header() -> None:
    html = (
        "<html><body><nav>Menu</nav><article><header><h1>Tiêu đề thông báo</h1>"
        "</header><p>Nội dung chính.</p></article></body></html>"
    )
    assert page_of(html, "//article").text == "Tiêu đề thông báo\nNội dung chính."
