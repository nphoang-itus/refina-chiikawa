"""Document dates (F4 step 4) and Vietnam-time display (features README “Time”).

Order: HTML meta (``article:published_time``, ``date``, ``DC.date``), PDF
``CreationDate``, then the first visible date in the text. Nothing parseable → None
(the report shows ``unknown``).
"""

import re
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")

_TEXT_DATE = re.compile(
    r"(?<!\d)(?:"
    r"(?P<d1>\d{1,2})/(?P<m1>\d{1,2})/(?P<y1>\d{4})"
    r"|(?P<d2>\d{1,2})-(?P<m2>\d{1,2})-(?P<y2>\d{4})"
    r"|(?P<y3>\d{4})-(?P<m3>\d{2})-(?P<d3>\d{2})"
    r"|ngày\s+(?P<d4>\d{1,2})\s+tháng\s+(?P<m4>\d{1,2})\s+năm\s+(?P<y4>\d{4})"
    r")(?!\d)",
    re.IGNORECASE,
)
_PDF_DATE = re.compile(
    r"^D:(?P<y>\d{4})(?P<m>\d{2})?(?P<d>\d{2})?(?P<H>\d{2})?(?P<M>\d{2})?(?P<S>\d{2})?"
    r"(?:(?P<z>Z)|(?P<sign>[+-])(?P<oh>\d{2})'?(?P<om>\d{2})?'?)?"
)


def _valid(year: str, month: str, day: str) -> date | None:
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def date_from_text(text: str) -> date | None:
    """The first valid visible date: dd/mm/yyyy, d-m-yyyy, yyyy-mm-dd or the
    “ngày d tháng m năm yyyy” form."""
    for match in _TEXT_DATE.finditer(text):
        for n in "1234":
            if match.group(f"y{n}"):
                found = _valid(match[f"y{n}"], match[f"m{n}"], match[f"d{n}"])
                if found is not None:
                    return found
    return None


def date_from_meta(value: str | None) -> date | None:
    """An ISO 8601 date or datetime from an HTML meta tag, as a Vietnam date."""
    if not value:
        return None
    value = value.strip()
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return date_from_text(value)
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(VIETNAM)
    return parsed.date()


def date_from_pdf(value: str | None) -> date | None:
    """A PDF date string such as ``D:20260709153000+07'00'``, as a Vietnam date."""
    match = _PDF_DATE.match(value.strip()) if value else None
    if match is None:
        return None
    try:
        parsed = datetime(
            int(match["y"]),
            int(match["m"] or 1),
            int(match["d"] or 1),
            int(match["H"] or 0),
            int(match["M"] or 0),
            int(match["S"] or 0),
        )
    except ValueError:
        return None
    if match["z"]:
        return parsed.replace(tzinfo=UTC).astimezone(VIETNAM).date()
    if match["sign"]:
        minutes = int(match["oh"]) * 60 + int(match["om"] or 0)
        zone = timezone(
            timedelta(minutes=minutes if match["sign"] == "+" else -minutes)
        )
        return parsed.replace(tzinfo=zone).astimezone(VIETNAM).date()
    return parsed.date()


def document_date(
    meta: Iterable[str | None] = (), pdf_creation: str | None = None, text: str = ""
) -> date | None:
    """Apply the F4 order: meta values (in the order given), PDF date, then text."""
    for value in meta:
        found = date_from_meta(value)
        if found is not None:
            return found
    return date_from_pdf(pdf_creation) or date_from_text(text)


def today_vietnam(now: datetime | None = None) -> date:
    """Today's date in Vietnam time, for prompts that interpret time."""
    return (now or datetime.now(UTC)).astimezone(VIETNAM).date()


def display_vietnam(moment: datetime) -> str:
    """``HH:mm dd/MM/yyyy`` in GMT+7 for an aware datetime."""
    if moment.tzinfo is None:
        raise ValueError("expected an aware datetime")
    return moment.astimezone(VIETNAM).strftime("%H:%M %d/%m/%Y")
