"""Column profiling (hand-checked statistics) and outlier detection."""

import math

import pytest

from data_science_toolkit_fa.outliers import iqr_outliers, zscore_outliers
from data_science_toolkit_fa.profile import (
    load_csv_text,
    profile_column,
    profile_dataset,
    quantile,
)


def test_quantile_linear_interpolation():
    values = [1.0, 2.0, 3.0, 4.0]
    assert quantile(values, 0.25) == 1.75
    assert quantile(values, 0.5) == 2.5
    assert quantile(values, 0.75) == 3.25
    assert quantile([7.0], 0.9) == 7.0


def test_numeric_profile_hand_checked():
    # Classic textbook set: mean 5, median 4.5, sum of squared
    # deviations 32, moment skewness 0.65625.
    column = profile_column("x", ["2", "4", "4", "4", "5", "5", "7", "9"])
    assert column.kind == "integer"
    assert column.count == 8 and column.missing == 0 and column.unique == 5
    assert column.mean == 5.0
    assert column.median == 4.5
    assert column.std == pytest.approx(math.sqrt(32 / 7))  # sample std
    assert column.q1 == 4.0 and column.q3 == 5.5
    assert column.minimum == 2.0 and column.maximum == 9.0
    assert column.skewness == pytest.approx(0.65625)


def test_missing_and_persian_digits_in_profile():
    column = profile_column("درآمد", ["۱۰۰", "", "نامشخص", "300", "NA"])
    assert column.kind == "integer"
    assert column.missing == 3
    assert column.missing_pct == pytest.approx(60.0)
    assert column.mean == 200.0


def test_float_column_kind_and_single_value_std():
    column = profile_column("امتیاز", ["3.5"])
    assert column.kind == "numeric"
    assert column.std is None  # sample std undefined for n=1
    assert column.skewness == 0.0


def test_one_word_makes_column_text_not_numeric():
    column = profile_column("mixed", ["1", "2", "سه", "4", "5", "6", "7"])
    assert not column.is_numeric
    assert column.mean is None


def test_date_boolean_categorical_kinds():
    jalali = profile_column("تاریخ", ["1402/01/01", "۱۴۰۳/۰۶/۱۵", "1401/12/29"])
    assert jalali.kind == "jalali_date"
    assert jalali.date_min == "1401-12-29"
    assert jalali.date_max == "1403-06-15"

    gregorian = profile_column("date", ["2024-03-20", "2023-01-01"])
    assert gregorian.kind == "gregorian_date"
    assert gregorian.date_min == "2023-01-01"

    boolean = profile_column("فعال", ["بله", "خیر", "بله"])
    assert boolean.kind == "boolean"
    assert boolean.top_values[0] == ("بله", 2)

    categorical = profile_column("شهر", ["تهران", "تبریز", "تهران", "مشهد", "تهران"])
    assert categorical.kind == "categorical"
    assert categorical.unique == 3
    assert categorical.top_values[0] == ("تهران", 3)

    empty = profile_column("خالی", ["", "نامشخص"])
    assert empty.kind == "empty" and empty.missing == 2


def test_load_csv_semicolon_bom_and_ragged_rows():
    fieldnames, rows = load_csv_text("﻿a;b\n1;2\n3\n4;5;6\n")
    assert fieldnames == ["a", "b"]
    assert rows[1] == {"a": "3", "b": ""}  # padded as missing
    assert rows[2] == {"a": "4", "b": "5"}  # extra cell dropped


def test_load_csv_duplicate_headers_disambiguated():
    fieldnames, rows = load_csv_text("x,x\n1,2\n")
    assert fieldnames == ["x", "x.1"]
    assert rows == [{"x": "1", "x.1": "2"}]


def test_dataset_profile_duplicates_and_missing():
    fieldnames, rows = load_csv_text("a,b\n1,تهران\n1,تهران\n,تبریز\n")
    profile = profile_dataset(fieldnames, rows)
    assert profile.row_count == 3
    assert profile.duplicate_rows == 1
    assert profile.total_missing == 1
    assert profile.missing_pct == pytest.approx(100 / 6)
    assert profile.column("a").missing == 1
    with pytest.raises(KeyError):
        profile.column("nope")


def test_iqr_outliers_known_fences():
    report = iqr_outliers([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100])
    assert report.lower_fence == -4.0  # Q1=3.5, Q3=8.5, IQR=5
    assert report.upper_fence == 16.0
    assert report.indices == [10]
    assert report.values == [100.0]
    assert report.pct == pytest.approx(100 / 11)


def test_iqr_outliers_respects_missing_positions():
    report = iqr_outliers([None, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100])
    assert report.indices == [11]  # index in the original list
    assert report.n == 11


def test_iqr_no_flags_for_tiny_or_constant_data():
    assert iqr_outliers([1, 2, 1000]).count == 0  # n < 4
    assert iqr_outliers([5.0] * 10).count == 0


def test_zscore_outliers_flags_extreme_value():
    report = zscore_outliers([10.0] * 20 + [100.0])
    assert report.indices == [20]  # z ≈ 4.47 > 3
    assert zscore_outliers([10.0] * 20 + [100.0], threshold=5.0).count == 0


def test_zscore_constant_and_missing():
    assert zscore_outliers([3.0, 3.0, 3.0]).count == 0
    assert zscore_outliers([None, None]).count == 0
    assert zscore_outliers([1.0]).count == 0
