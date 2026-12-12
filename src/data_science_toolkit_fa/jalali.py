"""Jalali (Persian solar) calendar: parsing, validation, conversion.

Conversion uses the arithmetic calendar with the published table of
33-year-cycle "break" years (the algorithm of Birashk, as implemented
by the well-known ``jalaali`` family of libraries).  It is exact for
the range that matters for data work — roughly Jalali years 1200–1500
(Gregorian 1821–2121) — and needs no third-party dependency.

>>> gregorian_to_jalali(2024, 3, 20)
(1403, 1, 1)
>>> jalali_to_gregorian(1403, 1, 1)
(2024, 3, 20)
>>> parse_jalali_date("۱۴۰۳/۰۱/۰۱")
(1403, 1, 1)
"""

from __future__ import annotations

import re
from datetime import date

from .normalize import normalize_digits

__all__ = [
    "JalaliDate",
    "is_leap_jalali_year",
    "jalali_month_days",
    "is_valid_jalali_date",
    "jalali_to_gregorian",
    "gregorian_to_jalali",
    "parse_jalali_date",
    "format_jalali_date",
    "to_gregorian_date",
    "from_gregorian_date",
]

#: A Jalali date as a ``(year, month, day)`` tuple.
JalaliDate = tuple[int, int, int]

# Break years of the 33-year leap cycles (Birashk).  Between successive
# breaks the leap pattern follows the regular 33-year rule.
_BREAKS = (
    -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210,
    1635, 2060, 2097, 2192, 2262, 2324, 2394, 2456, 3178,
)


def _div(a: int, b: int) -> int:
    """Integer division truncating toward zero (C-style)."""
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def _mod(a: int, b: int) -> int:
    return a - _div(a, b) * b


def _jal_cal(jy: int) -> tuple[int, int, int]:
    """Return ``(leap, gregorian_year, march_day)`` for Jalali year ``jy``.

    ``leap`` is 0 when ``jy`` itself is a leap year, else the number of
    years since the last leap year.  Farvardin 1 of ``jy`` falls on
    March ``march_day`` of ``gregorian_year``.
    """
    gy = jy + 621
    leap_j = -14
    jp = _BREAKS[0]
    jump = 0
    for jm in _BREAKS[1:]:
        jump = jm - jp
        if jy < jm:
            break
        leap_j += _div(jump, 33) * 8 + _div(_mod(jump, 33), 4)
        jp = jm
    n = jy - jp
    leap_j += _div(n, 33) * 8 + _div(_mod(n, 33) + 3, 4)
    if _mod(jump, 33) == 4 and jump - n == 4:
        leap_j += 1
    leap_g = _div(gy, 4) - _div((_div(gy, 100) + 1) * 3, 4) - 150
    march = 20 + leap_j - leap_g
    if jump - n < 6:
        n = n - jump + _div(jump + 4, 33) * 33
    leap = _mod(_mod(n + 1, 33) - 1, 4)
    if leap == -1:
        leap = 4
    return leap, gy, march


def is_leap_jalali_year(year: int) -> bool:
    """True if the Jalali year is a leap year (Esfand has 30 days).

    >>> is_leap_jalali_year(1403), is_leap_jalali_year(1402)
    (True, False)
    """
    return _jal_cal(year)[0] == 0


def jalali_month_days(year: int, month: int) -> int:
    """Number of days in a Jalali month (31/30, Esfand 29 or 30)."""
    if not 1 <= month <= 12:
        raise ValueError(f"Jalali month out of range: {month}")
    if month <= 6:
        return 31
    if month <= 11:
        return 30
    return 30 if is_leap_jalali_year(year) else 29


def is_valid_jalali_date(year: int, month: int, day: int) -> bool:
    """True if ``(year, month, day)`` is a real Jalali calendar date."""
    return (
        _BREAKS[0] <= year < _BREAKS[-1]
        and 1 <= month <= 12
        and 1 <= day <= jalali_month_days(year, month)
    )


def _g2d(gy: int, gm: int, gd: int) -> int:
    """Gregorian date to Julian day number."""
    d = (
        _div((gy + _div(gm - 8, 6) + 100100) * 1461, 4)
        + _div(153 * _mod(gm + 9, 12) + 2, 5)
        + gd
        - 34840408
    )
    return d - _div(_div(gy + 100100 + _div(gm - 8, 6), 100) * 3, 4) + 752


def _d2g(jdn: int) -> tuple[int, int, int]:
    """Julian day number to Gregorian ``(year, month, day)``."""
    j = 4 * jdn + 139361631
    j = j + _div(_div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908
    i = _div(_mod(j, 1461), 4) * 5 + 308
    gd = _div(_mod(i, 153), 5) + 1
    gm = _mod(_div(i, 153), 12) + 1
    gy = _div(j, 1461) - 100100 + _div(8 - gm, 6)
    return gy, gm, gd


def _j2d(jy: int, jm: int, jd: int) -> int:
    """Jalali date to Julian day number."""
    _, gy, march = _jal_cal(jy)
    return _g2d(gy, 3, march) + (jm - 1) * 31 - _div(jm, 7) * (jm - 7) + jd - 1


def _d2j(jdn: int) -> JalaliDate:
    """Julian day number to Jalali ``(year, month, day)``."""
    gy = _d2g(jdn)[0]
    jy = gy - 621
    leap, _, march = _jal_cal(jy)
    jdn1f = _g2d(gy, 3, march)
    k = jdn - jdn1f
    if k >= 0:
        if k <= 185:  # first six months, 31 days each
            return jy, 1 + _div(k, 31), _mod(k, 31) + 1
        k -= 186
    else:
        jy -= 1
        k += 179
        if leap == 1:  # previous year was a leap year
            k += 1
    return jy, 7 + _div(k, 30), _mod(k, 30) + 1


def jalali_to_gregorian(year: int, month: int, day: int) -> tuple[int, int, int]:
    """Convert a Jalali date to Gregorian ``(year, month, day)``.

    Raises :class:`ValueError` for a date that does not exist.
    """
    if not is_valid_jalali_date(year, month, day):
        raise ValueError(f"invalid Jalali date: {year}-{month:02d}-{day:02d}")
    return _d2g(_j2d(year, month, day))


def gregorian_to_jalali(year: int, month: int, day: int) -> JalaliDate:
    """Convert a Gregorian date to Jalali ``(year, month, day)``."""
    date(year, month, day)  # raises ValueError if not a real date
    return _d2j(_g2d(year, month, day))


def to_gregorian_date(jalali: JalaliDate) -> date:
    """Convert a Jalali ``(y, m, d)`` tuple to :class:`datetime.date`."""
    return date(*jalali_to_gregorian(*jalali))


def from_gregorian_date(value: date) -> JalaliDate:
    """Convert a :class:`datetime.date` to a Jalali ``(y, m, d)`` tuple."""
    return gregorian_to_jalali(value.year, value.month, value.day)


_DATE_RE = re.compile(
    r"^\s*(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*$"
)


def parse_jalali_date(text: str) -> JalaliDate | None:
    """Parse ``YYYY-MM-DD`` / ``YYYY/MM/DD`` (any digit set) as Jalali.

    Returns ``None`` — never raises — when the text is not a valid
    Jalali date, which makes it safe to run over a whole CSV column.
    A four-digit year is required so ambiguous ``03/04/05`` cells are
    not silently guessed at.

    >>> parse_jalali_date("1403/12/30")  # 1403 is a leap year
    (1403, 12, 30)
    >>> parse_jalali_date("1402/12/30") is None  # 1402 is not
    True
    """
    match = _DATE_RE.match(normalize_digits(text))
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    if not is_valid_jalali_date(year, month, day):
        return None
    return year, month, day


def format_jalali_date(jalali: JalaliDate) -> str:
    """Format a Jalali tuple as zero-padded ``YYYY-MM-DD`` (ASCII digits)."""
    year, month, day = jalali
    return f"{year:04d}-{month:02d}-{day:02d}"
