from app.text.sentences import split_sentences


def texts(text: str) -> list[str]:
    return [s.text for s in split_sentences(text)]


def test_numbers_percent_and_dates_do_not_split() -> None:
    text = (
        "Vốn điều lệ là 1.000.000.000 đồng. Tỷ lệ chi trả 30%. "
        "Ngày đăng ký cuối cùng: 10.07.2026 và ngày thanh toán 24/07/2026. Xong."
    )
    assert texts(text) == [
        "Vốn điều lệ là 1.000.000.000 đồng.",
        "Tỷ lệ chi trả 30%.",
        "Ngày đăng ký cuối cùng: 10.07.2026 và ngày thanh toán 24/07/2026.",
        "Xong.",
    ]


def test_abbreviations_do_not_split() -> None:
    text = (
        "Trụ sở tại TP.HCM và Tp. Hà Nội. CTCP Hòa Phát họp ĐHĐCĐ. "
        "Ông Nguyễn V. An là TS. Kinh tế. Hết."
    )
    assert texts(text) == [
        "Trụ sở tại TP.HCM và Tp. Hà Nội.",
        "CTCP Hòa Phát họp ĐHĐCĐ.",
        "Ông Nguyễn V. An là TS. Kinh tế.",
        "Hết.",
    ]


def test_lines_and_list_items_end_sentences() -> None:
    text = "Nội dung thông qua:\n- Chia cổ tức 10%\n- Tăng vốn điều lệ\n\nKết thúc"
    assert texts(text) == [
        "Nội dung thông qua:",
        "- Chia cổ tức 10%",
        "- Tăng vốn điều lệ",
        "Kết thúc",
    ]


def test_lowercase_after_period_does_not_split() -> None:
    assert texts("Giá 10 nghìn đ. mỗi cổ phiếu.") == ["Giá 10 nghìn đ. mỗi cổ phiếu."]


def test_question_exclamation_ellipsis_and_quotes() -> None:
    text = "Có thật không? “Chắc chắn x2!” Rồi sao… Chờ xem."
    assert texts(text) == ["Có thật không?", "“Chắc chắn x2!”", "Rồi sao…", "Chờ xem."]


def test_ids_are_stable_and_offsets_map_to_source() -> None:
    text = "  Câu một.   Câu  hai.\n\n  Câu ba.  "
    sentences = split_sentences(text)
    assert [s.id for s in sentences] == [0, 1, 2]
    assert [text[s.start : s.end] for s in sentences] == [
        "Câu một.",
        "Câu  hai.",
        "Câu ba.",
    ]
    assert sentences[1].text == "Câu hai."
    assert split_sentences(text) == sentences


def test_numbered_list_markers_do_not_split() -> None:
    text = "1. Địa điểm: trụ sở. 2. Giấy tờ: căn cước.\nII. Nội dung khác\na. Mục nhỏ"
    assert texts(text) == [
        "1. Địa điểm: trụ sở.",
        "2. Giấy tờ: căn cước.",
        "II. Nội dung khác",
        "a. Mục nhỏ",
    ]
