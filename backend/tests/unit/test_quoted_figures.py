"""F4 “Figures must be quoted”: support counts only when the figures are quoted."""

import pytest

from app.verification.figures import all_quoted, figures

NOTICE = (
    "Ngày đăng ký cuối cùng: 02/12/2025.",
    "Tạm ứng cổ tức đợt 1 năm 2025 bằng tiền - Tỷ lệ thực hiện: 10%/cổ phiếu.",
    "01 cổ phiếu được nhận 1.000 đồng - Ngày thanh toán: 12/12/2025.",
)


@pytest.mark.parametrize(
    ("claim", "excerpt"),
    [
        ("mỗi cổ phiếu nhận 1.000 đồng", "được nhận 1.000 đồng)"),
        ("mỗi cổ phiếu nhận 1000 VND", "được nhận 1.000 đồng)"),
        ("phạt 1,5 tỷ đồng", "Phạt tiền 1.500.000.000 đồng"),
        ("vốn 10.600 tỷ", "tăng vốn hơn 10.600 tỷ đồng"),
        ("niêm yết 285 triệu cổ phiếu", "số lượng 285.000.000 cổ phiếu"),
        ("tỷ lệ 10 phần trăm", "Tỷ lệ thực hiện: 10%/cổ phiếu"),
        ("lãi 7,5%", "đạt 7,5 %"),
        ("tỷ lệ 10:1", "Tỷ lệ thực hiện: 10 : 1"),
        ("ngày 10/7/2026", "Ngày đăng ký cuối cùng: 10/07/2026"),
        ("ngày 10/7/2026", "ngày 10 tháng 7 năm 2026"),
        ("ngày 10/7/2026", "từ ngày 2026-07-10"),
        ("chốt ngày 10/7", "ngày đăng ký: 10/07/2026"),
        ("trong tháng 12/2026", "kể từ ngày 10/12/2026"),
        ("trong tháng 12 năm 2026", "trong tháng 12/2026"),
        ("cổ tức năm 2025", "ngày thanh toán 12/12/2025"),
        ("cổ tức đợt 2 của công ty", "không nêu con số nào"),
        ("kế hoạch đã được thông qua", "bất kỳ"),
        ("năm 2025 đồng thời tỷ lệ 10%", "cổ tức năm 2025 là 10%"),
    ],
)
def test_the_same_figure_matches_across_forms(claim: str, excerpt: str) -> None:
    assert all_quoted([claim], [excerpt])


@pytest.mark.parametrize(
    "claim",
    [
        "mỗi cổ phiếu nhận 3.000 đồng, ngày đăng ký cuối cùng 02/12/2025",
        "tỷ lệ 30%",
        "mỗi cổ phiếu nhận 10 đồng",
        "tỷ lệ 1.000%",
        "ngày đăng ký cuối cùng 02/12/2026",
        "chốt ngày 03/12",
        "trong tháng 11/2025",
        "cổ tức năm 2024",
        "tỷ lệ 1:10",
        "tổng 1.000 tỷ đồng",
    ],
)
def test_a_figure_the_source_does_not_state_is_missing(claim: str) -> None:
    assert not all_quoted([claim], NOTICE)


def test_bare_ordinals_are_not_figures() -> None:
    assert figures("đợt 1, quý 3, ông Hai, 500 người") == frozenset()


def test_figures_of_the_restatement_are_required_too() -> None:
    assert not all_quoted(["chia cổ tức", "chia cổ tức 3.000 đồng"], NOTICE)
