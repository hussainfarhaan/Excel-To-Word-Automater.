from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def normalize_text(value: object) -> str:
    """Normalize text for loose comparison while preserving meaning."""
    text = str(value or "").strip().lower()
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text


def compact_text(value: object) -> str:
    """Normalize text aggressively for punctuation/spacing-insensitive matching."""
    return re.sub(r"[^a-z0-9]", "", normalize_text(value))


def placeholder_name(column_name: str) -> str:
    name = normalize_text(column_name)
    name = re.sub(r"[^a-z0-9]+", "_", name)
    name = name.strip("_")
    return name or "value"


def candidate_variants(value: str) -> list[str]:
    """Generate common display variants for tender fields."""
    raw = str(value or "").strip()
    variants = {raw}

    normalized = normalize_text(raw)
    if normalized:
        variants.add(normalized)

    number = _parse_number(raw)
    if number is not None:
        integer = int(number)
        variants.add(str(integer))
        variants.add(f"{integer:,}")
        variants.add(_indian_grouping(integer))
        variants.add(f"Rs. {_indian_grouping(integer)}")
        variants.add(f"Rs {_indian_grouping(integer)}")
        variants.add(f"₹{_indian_grouping(integer)}")

    date_value = _parse_date(raw)
    if date_value is not None:
        variants.add(date_value.strftime("%Y-%m-%d"))
        variants.add(date_value.strftime("%d/%m/%Y"))
        variants.add(date_value.strftime("%d.%m.%Y"))
        variants.add(date_value.strftime("%d-%m-%Y"))
        variants.add(date_value.strftime("%d %B %Y"))
        variants.add(date_value.strftime("%d %b %Y"))

    return [variant for variant in variants if variant]


def format_value_like(value: str, sample_text: str) -> str:
    """Format a row value using the style observed in the source document."""
    raw = str(value or "").strip()
    sample = str(sample_text or "")
    number = _parse_number(raw)
    if number is None:
        return raw

    if number == number.to_integral_value():
        formatted_number = _indian_grouping(int(number))
    else:
        formatted_number = f"{number:,.2f}"

    sample_lower = sample.lower()
    if "₹" in sample:
        return f"₹{formatted_number}"
    if "rs." in sample_lower:
        return f"Rs. {formatted_number}"
    if re.search(r"\brs\b", sample_lower):
        return f"Rs {formatted_number}"
    if "," in sample:
        return formatted_number

    return raw


def _parse_number(value: str) -> Decimal | None:
    cleaned = re.sub(r"(?i)\b(rs\.?|inr)\b", "", value)
    cleaned = cleaned.replace("₹", "").replace(",", "").strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", cleaned):
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(value: str) -> datetime | None:
    text = str(value or "").strip()
    if not text:
        return None

    for fmt in (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d.%m.%Y",
        "%d-%m-%Y",
        "%d %B %Y",
        "%d %b %Y",
    ):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _indian_grouping(number: int) -> str:
    sign = "-" if number < 0 else ""
    digits = str(abs(number))
    if len(digits) <= 3:
        return sign + digits
    head = digits[:-3]
    tail = digits[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return sign + ",".join(groups + [tail])
