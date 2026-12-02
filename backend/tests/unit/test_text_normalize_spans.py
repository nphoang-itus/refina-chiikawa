import hashlib
import unicodedata

import pytest

from app.text.normalize import digest, normalize
from app.text.spans import find_span, fold, locate


def test_normalize_nfc_newlines_and_whitespace() -> None:
    decomposed = unicodedata.normalize("NFD", "Cổ tức")
    assert normalize(f"  {decomposed}\r\n\r\n bằng\t tiền \r") == "Cổ tức bằng tiền"


def test_digest_is_sha256_of_normalized_text() -> None:
    expected = hashlib.sha256("Cổ tức 10%".encode()).hexdigest()
    assert digest("  Cổ   tức\r\n10% ") == expected
    assert digest(unicodedata.normalize("NFD", "Cổ tức 10%")) == expected


@pytest.mark.parametrize(
    ("text", "folded"),
    [
        ("Đại hội đồng CỔ ĐÔNG", "dai hoi dong co dong"),
        ("  Ưu   đãi\n\tƠn ", "uu dai on"),
        ("Thủy sản Bến Lạch", "thuy san ben lach"),
    ],
)
def test_fold(text: str, folded: str) -> None:
    assert fold(text) == folded


def test_locate_returns_original_substring_without_diacritics() -> None:
    message = "Tin nội bộ:  Công ty  CP Thủy sản\nBến Lạch sắp được mua lại."
    assert locate(message, "cong ty cp thuy san ben lach") == (
        "Công ty  CP Thủy sản\nBến Lạch"
    )


def test_locate_with_decomposed_needle_and_haystack() -> None:
    haystack = unicodedata.normalize("NFD", "Cam kết lãi 30%/tháng")
    found = locate(haystack, "LÃI 30%/THÁNG")
    assert found == "lãi 30%/tháng"


def test_first_match_wins_and_offsets_are_exact() -> None:
    text = "cổ tức, rồi Cổ Tức"
    span = find_span(text, "co tuc")
    assert span == (0, 6)


@pytest.mark.parametrize("needle", ["", "   ", "không có trong văn bản"])
def test_no_match(needle: str) -> None:
    assert locate("Cổ tức bằng tiền", needle) is None


def test_whitespace_in_needle_matches_any_whitespace_run() -> None:
    assert locate("vào   ngay\n kẻo lỡ", "vao ngay keo lo") == "vào   ngay\n kẻo lỡ"
