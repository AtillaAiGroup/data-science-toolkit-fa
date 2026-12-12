"""Persian/Arabic digit and number normalisation.

Real-world Iranian CSV exports (Excel with a Persian locale, web forms,
hand-typed sheets) routinely mix three digit sets — ASCII ``0-9``,
Persian ``۰-۹`` (U+06F0–U+06F9) and Arabic-Indic ``٠-٩``
(U+0660–U+0669) — plus the Arabic thousands separator ``٬``
(U+066C), the decimal separator ``٫`` (U+066B) and the percent sign
``٪`` (U+066A).  This module folds all of that into plain ASCII so the
rest of the toolkit can parse numbers with the standard library only.
"""

from __future__ import annotations

import re

__all__ = [
    "MISSING_TOKENS",
    "normalize_digits",
    "to_persian_digits",
    "normalize_number_text",
    "parse_number",
    "is_missing",
]

#: Cell values treated as missing (compared case-insensitively, after
#: stripping).  Includes the Persian words commonly typed for "empty".
MISSING_TOKENS = frozenset(
    {
        "",
        "-",
        "--",
        "—",
        "na",
        "n/a",
        "nan",
        "null",
        "none",
        "nil",
        "?",
        "نامشخص",
        "ندارد",
        "خالی",
    }
)

_DIGIT_MAP: dict[int, str] = {}
for _i in range(10):
    _DIGIT_MAP[0x06F0 + _i] = str(_i)  # Persian ۰-۹
    _DIGIT_MAP[0x0660 + _i] = str(_i)  # Arabic-Indic ٠-٩

_TO_PERSIAN = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")

# A plain decimal number after normalisation: optional sign, digits with
# an optional fractional part, optional exponent.
_NUMBER_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")


def normalize_digits(text: str) -> str:
    """Fold Persian/Arabic-Indic digits to ASCII; leave the rest as-is.

    >>> normalize_digits("سال ۱۴۰۳ و ١٤٠٣")
    'سال 1403 و 1403'
    """
    return text.translate(_DIGIT_MAP)


def to_persian_digits(text: str) -> str:
    """Render ASCII digits as Persian digits (for display only).

    >>> to_persian_digits("1403-01-01")
    '۱۴۰۳-۰۱-۰۱'
    """
    return text.translate(_TO_PERSIAN)


def normalize_number_text(text: str) -> str:
    """Normalise a numeric cell to an ASCII, ``float()``-ready string.

    Handles Persian/Arabic digits, ``٬`` and ``,`` thousands
    separators, the ``٫`` decimal separator, a trailing ``٪``/``%``
    (kept as a marker the caller can see — see :func:`parse_number`),
    surrounding whitespace and the Unicode minus sign.

    >>> normalize_number_text("۱٬۲۳۴٫۵")
    '1234.5'
    >>> normalize_number_text(" 12,500 ")
    '12500'
    """
    cleaned = normalize_digits(text.strip())
    cleaned = cleaned.replace("−", "-").replace("٬", "").replace("٫", ".")
    # A comma is a thousands separator only in the 1,234 / 12,345,678
    # shape; otherwise (e.g. a lone "1,5" from a European export) it is
    # treated as a decimal comma.
    if re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", cleaned):
        cleaned = cleaned.replace(",", "")
    elif re.fullmatch(r"[+-]?\d+,\d+", cleaned):
        cleaned = cleaned.replace(",", ".")
    return cleaned.replace(" ", "").replace(" ", "")


def parse_number(text: str) -> float | None:
    """Parse a cell as a number, or return ``None`` if it is not one.

    A trailing ``٪`` or ``%`` divides by 100, so ``"۱۲٪"`` is ``0.12``.
    Missing tokens (see :data:`MISSING_TOKENS`) also return ``None``;
    use :func:`is_missing` to tell "empty" apart from "not a number".

    >>> parse_number("۱٬۲۵۰")
    1250.0
    >>> parse_number("۱۲٪")
    0.12
    >>> parse_number("تهران") is None
    True
    """
    if is_missing(text):
        return None
    cleaned = normalize_number_text(text)
    percent = cleaned.endswith(("%", "٪"))
    if percent:
        cleaned = cleaned[:-1]
    if not _NUMBER_RE.match(cleaned):
        return None
    value = float(cleaned)
    return value / 100.0 if percent else value


def is_missing(text: str | None) -> bool:
    """True if a cell counts as missing (empty or a known placeholder).

    >>> is_missing("  "), is_missing("نامشخص"), is_missing("0")
    (True, True, False)
    """
    if text is None:
        return True
    return normalize_digits(text.strip()).lower() in MISSING_TOKENS
