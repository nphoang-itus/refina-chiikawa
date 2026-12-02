"""Build the PDF fixtures for the PDF text tests (CHECKLIST P5.6).

Run from backend/: ``uv run --locked python tests/fixtures/make_pdfs.py``.
No PDF library is needed: the files are written by hand, all content is fictional.

- ``text.pdf``: two pages of Vietnamese text in a simple font with a ToUnicode map,
  lines wrapped inside sentences and numbers, a numbered list, and a CreationDate.
- ``scanned.pdf``: one page with only an image (no text layer).
- ``legacy_font.pdf``: Vietnamese encoded in TCVN3 bytes with a WinAnsi font and
  no ToUnicode map, so the text layer reads as “Cæ tøc” instead of “Cổ tức”.
"""

from pathlib import Path

OUT = Path(__file__).parent / "pdf"

TEXT_PAGES = [
    [
        "THÔNG BÁO TRẢ CỔ TỨC",
        "Công ty Cổ phần Ví Dụ Xanh (fixture hư cấu) thông báo trả cổ tức năm 2025 với",
        "tỷ lệ 12%/cổ phiếu, tương đương tổng số tiền dự kiến 36.000.",
        "000.000 đồng. Ngày đăng ký cuối cùng là 10/07/2026.",
        "Ngày thanh toán: 24/07/2026.",
        "",
        "1. Địa điểm: trụ sở công ty tại TP.HCM.",
        "2. Giấy tờ: căn cước công dân.",
    ],
    ["Hội đồng quản trị chịu trách nhiệm về nội dung thông báo này."],
]

LEGACY_LINES = [
    "Công ty cổ phần Ví Dụ Xanh thông báo trả cổ tức bằng tiền năm 2025.",
    "Tỷ lệ thực hiện: 12%/cổ phiếu. Ngày đăng ký cuối cùng: 10/07/2026.",
]

# TCVN3 (ABC) single-byte codes for lower-case Vietnamese letters. Upper-case
# accented letters live in a separate TCVN3 font, so the fixture avoids them.
TCVN3 = dict(
    zip(
        "àảãáạăằẳẵắặâầẩẫấậđèẻẽéẹêềểễếệìỉĩíịòỏõóọôồổỗốộơờởỡớợùủũúụưừửữứựỳỷỹýỵ",
        bytes(
            [
                0xB5, 0xB6, 0xB7, 0xB8, 0xB9, 0xA8, 0xBB, 0xBC, 0xBD, 0xBE, 0xC6,
                0xA9, 0xC7, 0xC8, 0xC9, 0xCA, 0xCB, 0xAE, 0xCC, 0xCE, 0xCF, 0xD0,
                0xD1, 0xAA, 0xD2, 0xD3, 0xD4, 0xD5, 0xD6, 0xD7, 0xD8, 0xDC, 0xDD,
                0xDE, 0xDF, 0xE1, 0xE2, 0xE3, 0xE4, 0xAB, 0xE5, 0xE6, 0xE7, 0xE8,
                0xE9, 0xAC, 0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xF1, 0xF2, 0xF3,
                0xF4, 0xAD, 0xF5, 0xF6, 0xF7, 0xF8, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD,
                0xFE,
            ]
        ),
        strict=True,
    )
)  # fmt: skip


def tcvn3(text: str) -> bytes:
    return bytes(TCVN3[c] if c in TCVN3 else ord(c) for c in text)


def pdf_bytes(objects: list[bytes], info: bytes | None = None) -> bytes:
    """Serialise numbered objects (1..n, object 1 is the catalog) with an xref."""
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    info_ref = b""
    if info is not None:
        offsets.append(len(out))
        out += b"%d 0 obj\n" % (len(objects) + 1) + info + b"\nendobj\n"
        info_ref = b" /Info %d 0 R" % (len(objects) + 1)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(offsets) + 1)
    out += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R%s >>\n" % (len(offsets) + 1, info_ref)
    out += b"startxref\n%d\n%%%%EOF\n" % xref
    return bytes(out)


def stream(data: bytes, extra: bytes = b"") -> bytes:
    return b"<< /Length %d%s >>\nstream\n" % (len(data), extra) + data + b"\nendstream"


def text_content(lines: list[bytes]) -> bytes:
    ops = [b"BT /F1 11 Tf 14 TL 50 790 Td"]
    for line in lines:
        ops.append(b"<" + line.hex().encode() + b"> Tj T*")
    ops.append(b"ET")
    return b"\n".join(ops)


def pages_pdf(
    contents: list[bytes], font: bytes, extra_objects: list[bytes], info: bytes
) -> bytes:
    """Catalog, Pages, Font, extra objects, then one Page and content per page."""
    n_fixed = 3 + len(extra_objects)
    page_ids = [n_fixed + 1 + 2 * i for i in range(len(contents))]
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [%s] /Count %d >>"
        % (b" ".join(b"%d 0 R" % p for p in page_ids), len(contents)),
        font,
        *extra_objects,
    ]
    for page_id, content in zip(page_ids, contents, strict=True):
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 3 0 R >> /XObject << /Im1 %d 0 R >> >> "
            b"/Contents %d 0 R >>" % (n_fixed, page_id + 1)
            if b"/Im1" in content
            else b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>"
            % (page_id + 1)
        )
        objects.append(stream(content))
    return pdf_bytes(objects, info)


def text_pdf() -> bytes:
    chars = sorted(
        {c for page in TEXT_PAGES for line in page for c in line if ord(c) > 126}
    )
    if len(chars) > 128:
        raise ValueError("too many distinct characters for one simple font")
    code = {c: 128 + i for i, c in enumerate(chars)}

    def encode(line: str) -> bytes:
        return bytes(code.get(c, ord(c)) for c in line)

    cmap_entries = b"\n".join(b"<%02X> <%04X>" % (code[c], ord(c)) for c in chars)
    cmap = (
        b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n"
        b"/CMapName /FixtureVi def /CMapType 2 def\n"
        b"1 begincodespacerange <00> <FF> endcodespacerange\n"
        b"1 beginbfrange <20> <7E> <0020> endbfrange\n"
        b"%d beginbfchar\n%s\nendbfchar\n"
        b"endcmap CMapName currentdict /CMap defineresource pop end end"
    ) % (len(chars), cmap_entries)
    font = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/FirstChar 32 /LastChar 255 /Widths [%s] /ToUnicode 4 0 R >>"
        % b" ".join([b"500"] * 224)
    )
    contents = [text_content([encode(line) for line in page]) for page in TEXT_PAGES]
    return pages_pdf(
        contents,
        font,
        [stream(cmap)],
        b"<< /Producer (FinMirror fixture) /CreationDate (D:20260702111905+07'00') >>",
    )


def scanned_pdf() -> bytes:
    size = 16
    pixels = bytes((x * 16 + y * 8) % 256 for y in range(size) for x in range(size))
    image = stream(
        pixels,
        b" /Type /XObject /Subtype /Image /Width %d /Height %d "
        b"/ColorSpace /DeviceGray /BitsPerComponent 8" % (size, size),
    )
    font = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    return pages_pdf(
        [b"q 495 0 0 742 50 50 cm /Im1 Do Q"],
        font,
        [image],
        b"<< /Producer (FinMirror fixture) >>",
    )


def legacy_pdf() -> bytes:
    font = (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )
    lines = [tcvn3(line) for line in LEGACY_LINES]
    return pages_pdf(
        [text_content(lines)], font, [], b"<< /Producer (FinMirror fixture) >>"
    )


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "text.pdf").write_bytes(text_pdf())
    (OUT / "scanned.pdf").write_bytes(scanned_pdf())
    (OUT / "legacy_font.pdf").write_bytes(legacy_pdf())


if __name__ == "__main__":
    main()
