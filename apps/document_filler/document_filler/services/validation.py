"""Romanian PV field parsing, formatting, and composition helpers."""

from __future__ import annotations

import re
from datetime import date
from typing import NamedTuple

RO_DATE_RE = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")

# Romanian amounts: 526,35 lei | 1.028.796,60 | optional " lei" suffix
AMOUNT_BODY_RE = re.compile(
    r"^"
    r"(?:\d{1,3}(?:\.\d{3})*|\d+)"  # integer part with optional thousand dots
    r"(?:,\d+)?"  # optional decimal comma part
    r"(?:\s*lei)?"
    r"\s*$",
    re.IGNORECASE,
)


class FieldIssue(NamedTuple):
    key: str
    label: str
    message: str


def parse_ro_date(text: str) -> date:
    """Parse DD.MM.YYYY; raises ValueError if invalid."""
    cleaned = text.strip()
    match = RO_DATE_RE.match(cleaned)
    if not match:
        msg = f"Expected date as DD.MM.YYYY, got {text!r}"
        raise ValueError(msg)
    day, month, year = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    return date(year, month, day)


def format_ro_date(value: date) -> str:
    return f"{value.day:02d}.{value.month:02d}.{value.year}"


def validate_ro_date(text: str) -> tuple[str | None, str | None]:
    """Return (formatted DD.MM.YYYY, error_message)."""
    stripped = text.strip()
    if not stripped:
        return None, None
    try:
        return format_ro_date(parse_ro_date(stripped)), None
    except ValueError:
        return None, "Introduceți data ca DD.MM.YYYY (ex. 23.10.2026)."


def validate_amount(text: str) -> tuple[str | None, str | None]:
    """Validate Romanian lei amount text; return normalized strip or error."""
    stripped = text.strip()
    if not stripped:
        return None, None
    if not AMOUNT_BODY_RE.match(stripped):
        return None, "Introduceți o sumă validă (ex. 526,35 lei sau 1.028.796,60)."
    return stripped, None


def compose_pv_line(serial: str, date_text: str, pattern: str) -> str:
    """Fill a PV number line pattern with serial and formatted date."""
    serial_clean = serial.strip()
    date_clean = date_text.strip()
    return pattern.format(serial=serial_clean, date=date_clean)


def format_period_start(value: date, style: str) -> str:
    if style == "day":
        return f"{value.day:02d}"
    if style == "day_month_dot":
        return f"{value.day:02d}.{value.month:02d}."
    if style == "full":
        return format_ro_date(value)
    return f"{value.day:02d}.{value.month:02d}"


def format_period_end(value: date, style: str) -> str:
    if style == "full":
        return format_ro_date(value)
    return f"{value.day:02d}.{value.month:02d}.{value.year}"


def compose_period(start: str, end: str, pattern: str) -> str:
    """Compose a service period string from formatted start/end fragments."""
    return pattern.format(start=start.strip(), end=end.strip())


RO_MONTHS = (
    "",
    "ianuarie",
    "februarie",
    "martie",
    "aprilie",
    "mai",
    "iunie",
    "iulie",
    "august",
    "septembrie",
    "octombrie",
    "noiembrie",
    "decembrie",
)


def format_month_year(value: date, style: str = "upper") -> str:
    """Spelled Romanian month + year (SEPTEMBRIE 2026 or Octombrie 2026)."""
    name = RO_MONTHS[value.month]
    if style == "title":
        name = name.capitalize()
    else:
        name = name.upper()
    return f"{name} {value.year}"


_ROMAN_QUARTER = {1: "I", 2: "II", 3: "III", 4: "IV"}


def format_trimester_year(value: date) -> str:
    """Romanian quarter label from a date (trimestrul III 2026)."""
    quarter = (value.month - 1) // 3 + 1
    return f"trimestrul {_ROMAN_QUARTER[quarter]} {value.year}"


def compose_period_from_dates(
    start: date,
    end: date,
    pattern: str,
    *,
    start_part: str = "day_month",
    end_part: str = "day_month_year",
    month_name_style: str = "upper",
) -> str:
    if pattern == "{month_year}":
        return format_month_year(start, month_name_style)
    return compose_period(
        format_period_start(start, start_part),
        format_period_end(end, end_part),
        pattern,
    )


def split_pv_sample(sample: str) -> tuple[str, str] | None:
    """Best-effort split of legacy full PV sample into (pattern_with_placeholders, serial)."""
    match = re.search(
        r"^(?P<prefix>.*?)(?P<serial>\d[\d\s]*?)\s+din\s+(?P<date>\d{1,2}\.\d{1,2}\.\d{4})\s*$",
        sample.strip(),
        re.IGNORECASE,
    )
    if not match:
        return None
    prefix = match.group("prefix")
    serial = re.sub(r"\s+", " ", match.group("serial").strip())
    pattern = f"{prefix}{{serial}} din {{date}}"
    return pattern, serial