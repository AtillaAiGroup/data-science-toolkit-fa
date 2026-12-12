"""Persian-digit normalisation and Jalali calendar conversion."""

from datetime import date, timedelta

import pytest

from data_science_toolkit_fa.jalali import (
    format_jalali_date,
    from_gregorian_date,
    gregorian_to_jalali,
    is_leap_jalali_year,
    is_valid_jalali_date,
    jalali_month_days,
    jalali_to_gregorian,
    parse_jalali_date,
    to_gregorian_date,
)
from data_science_toolkit_fa.normalize import (
    is_missing,
    normalize_digits,
    normalize_number_text,
    parse_number,
    to_persian_digits,
)


def test_normalize_digits_persian_and_arabic():
    assert normalize_digits("۱۴۰۳") == "1403"
    assert normalize_digits("١٤٠٣") == "1403"
    assert normalize_digits("سال ۱۴۰۳") == "سال 1403"


def test_to_persian_digits_round_trip():
    assert to_persian_digits("1403-01-01") == "۱۴۰۳-۰۱-۰۱"
    assert normalize_digits(to_persian_digits("0123456789")) == "0123456789"


def test_parse_number_persian_separators():
    assert parse_number("۱٬۲۳۴٫۵") == 1234.5
    assert parse_number("۱۲٬۵۰۰٬۰۰۰") == 12_500_000.0
    assert parse_number("-۳٫۵") == -3.5


def test_parse_number_ascii_shapes():
    assert parse_number("1,234,567") == 1_234_567.0  # thousands commas
    assert parse_number("1,5") == 1.5  # decimal comma
    assert parse_number(" 42 ") == 42.0
    assert parse_number("1.5e3") == 1500.0


def test_parse_number_percent():
    assert parse_number("۱۲٪") == pytest.approx(0.12)
    assert parse_number("25%") == 0.25


def test_parse_number_rejects_non_numbers():
    assert parse_number("تهران") is None
    assert parse_number("12a") is None
    assert parse_number("") is None
    assert parse_number("نامشخص") is None


def test_is_missing_tokens():
    for token in ["", "  ", "-", "NA", "null", "نامشخص", "ندارد"]:
        assert is_missing(token)
    assert not is_missing("0")
    assert not is_missing("تهران")
    assert is_missing(None)


def test_normalize_number_text():
    assert normalize_number_text("۱٬۲۳۴٫۵") == "1234.5"
    assert normalize_number_text("12,500") == "12500"


# --- Jalali ---------------------------------------------------------------

KNOWN_DATES = [
    # (gregorian, jalali) — Nowruz and other well-known anchors.
    ((2024, 3, 20), (1403, 1, 1)),
    ((2023, 3, 21), (1402, 1, 1)),
    ((2025, 3, 21), (1404, 1, 1)),  # 1403 is a leap year
    ((1979, 2, 11), (1357, 11, 22)),
    ((2000, 1, 1), (1378, 10, 11)),
    ((2024, 2, 29), (1402, 12, 10)),  # Gregorian leap day
]


@pytest.mark.parametrize("gregorian,jalali", KNOWN_DATES)
def test_known_date_conversions(gregorian, jalali):
    assert gregorian_to_jalali(*gregorian) == jalali
    assert jalali_to_gregorian(*jalali) == gregorian


def test_jalali_round_trip_over_decades():
    start = date(1990, 1, 1)
    for offset in range(0, 365 * 40, 37):  # sample ~40 years
        day = start + timedelta(days=offset)
        assert to_gregorian_date(from_gregorian_date(day)) == day


def test_leap_years_and_month_days():
    assert is_leap_jalali_year(1403)
    assert not is_leap_jalali_year(1402)
    assert is_leap_jalali_year(1399)
    assert jalali_month_days(1403, 1) == 31
    assert jalali_month_days(1403, 7) == 30
    assert jalali_month_days(1403, 12) == 30  # leap Esfand
    assert jalali_month_days(1402, 12) == 29


def test_validity_checks():
    assert is_valid_jalali_date(1403, 12, 30)
    assert not is_valid_jalali_date(1402, 12, 30)
    assert not is_valid_jalali_date(1403, 7, 31)  # Mehr has 30 days
    assert not is_valid_jalali_date(1403, 13, 1)
    with pytest.raises(ValueError):
        jalali_to_gregorian(1402, 12, 30)


def test_parse_jalali_date_formats():
    assert parse_jalali_date("1403-01-01") == (1403, 1, 1)
    assert parse_jalali_date("1403/1/1") == (1403, 1, 1)
    assert parse_jalali_date("۱۴۰۳/۰۱/۰۱") == (1403, 1, 1)
    assert parse_jalali_date("1402/12/30") is None  # does not exist
    assert parse_jalali_date("03/04/05") is None  # ambiguous, not guessed
    assert parse_jalali_date("تهران") is None


def test_format_jalali_date():
    assert format_jalali_date((1403, 1, 5)) == "1403-01-05"
