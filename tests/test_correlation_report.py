"""Correlation known values and Persian report generation."""

import json
import math

import pytest

from data_science_toolkit_fa import (
    SAMPLE_CSV,
    analyze_dataset,
    load_csv_text,
    to_html,
    to_json,
    to_markdown,
)
from data_science_toolkit_fa.correlation import (
    correlation_matrix,
    pearson,
    spearman,
    strongest_pairs,
)
from data_science_toolkit_fa.report import format_number
from data_science_toolkit_fa.sample import generate_sample_csv, generate_sample_rows


def test_pearson_known_values():
    assert pearson([1, 2, 3, 4], [1, 3, 2, 4]) == pytest.approx(0.8)
    assert pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)
    assert pearson([1, 2, 3], [6, 4, 2]) == pytest.approx(-1.0)
    assert pearson([1, 2, 3, 4], [1, 1, 1, 1]) is None  # zero variance
    assert pearson([1], [2]) is None


def test_pearson_pairwise_deletion():
    # Only rows 0, 2, 3 are complete: (1,1), (3,3), (4,4) -> r = 1.
    assert pearson([1, None, 3, 4], [1, 2, 3, 4]) == pytest.approx(1.0)
    assert pearson([None, None], [1, 2]) is None


def test_spearman_known_values_and_ties():
    assert spearman([1, 2, 3], [10, 20, 15]) == pytest.approx(0.5)
    # Ties share average ranks: r = 4.5 / sqrt(4.5 * 5).
    assert spearman([1, 2, 2, 3], [1, 2, 3, 4]) == pytest.approx(
        4.5 / math.sqrt(22.5)
    )
    # Monotone but non-linear: Spearman 1, Pearson below 1.
    assert spearman([1, 2, 3, 4], [1, 4, 9, 16]) == pytest.approx(1.0)
    assert pearson([1, 2, 3, 4], [1, 4, 9, 16]) < 0.99


def test_correlation_matrix_and_strongest_pairs():
    matrix = correlation_matrix(
        {"a": [1, 2, 3, 4], "b": [1, 3, 2, 4], "c": [4, 3, 2, 1]},
        method="pearson",
    )
    assert matrix.columns == ["a", "b", "c"]
    assert matrix.get("a", "a") == pytest.approx(1.0)
    assert matrix.get("a", "b") == pytest.approx(0.8)
    assert matrix.get("a", "c") == pytest.approx(-1.0)
    assert matrix.counts[0][1] == 4
    pairs = strongest_pairs(matrix, top_n=2)
    assert pairs[0][0:2] == ("a", "c") and pairs[0][2] == pytest.approx(-1.0)
    with pytest.raises(ValueError):
        correlation_matrix({"a": [1]}, method="kendall")


def test_sample_generator_is_deterministic_and_labelled_shape():
    assert generate_sample_csv() == SAMPLE_CSV
    assert generate_sample_csv(seed=7) != SAMPLE_CSV
    rows = generate_sample_rows(60)
    assert len(rows) == 60
    assert rows[29]["سن"] == "121"  # planted age outlier


def test_demo_analysis_finds_planted_problems():
    fieldnames, rows = load_csv_text(SAMPLE_CSV)
    result = analyze_dataset(fieldnames, rows)
    profile = result.profile
    assert profile.row_count == 60 and profile.column_count == 7
    assert profile.column("شهر").kind == "categorical"
    assert profile.column("تاریخ_ثبت‌نام").kind == "jalali_date"
    assert profile.column("فعال").kind == "boolean"
    assert profile.column("درآمد_ماهانه_تومان").missing == 4
    assert profile.column("امتیاز_رضایت").missing == 3
    # Planted outliers: age 121 (row index 29), two income spikes.
    assert result.outliers["سن"]["iqr"].indices == [29]
    assert result.outliers["درآمد_ماهانه_تومان"]["iqr"].indices == [11, 47]
    assert result.pearson is not None and result.spearman is not None
    # Experience drives income in the generator; rank correlation shows it.
    assert result.spearman.get("سابقه_کار_سال", "درآمد_ماهانه_تومان") > 0.5


def test_markdown_report_is_persian_and_complete():
    fieldnames, rows = load_csv_text(SAMPLE_CSV)
    report = to_markdown(analyze_dataset(fieldnames, rows))
    assert "# گزارش تحلیل اکتشافی داده" in report
    assert "پروفایل ستون‌ها" in report
    assert "ماتریس همبستگی پیرسون" in report
    assert "ماتریس همبستگی اسپیرمن" in report
    assert "داده‌های پرت" in report
    assert "atillai.ir" in report


def test_html_report_is_standalone_rtl():
    fieldnames, rows = load_csv_text("x,y\n1,2\n3,4\n5,6\n7,9\n")
    page = to_html(analyze_dataset(fieldnames, rows))
    assert '<html lang="fa" dir="rtl">' in page
    assert "پروفایل ستون‌ها" in page
    assert "http://" not in page.replace("https://atillai.ir", "")


def test_json_report_round_trip():
    fieldnames, rows = load_csv_text(SAMPLE_CSV)
    data = json.loads(to_json(analyze_dataset(fieldnames, rows)))
    assert data["profile"]["row_count"] == 60
    kinds = {c["name"]: c["kind"] for c in data["profile"]["columns"]}
    assert kinds["تاریخ_ثبت‌نام"] == "jalali_date"
    assert data["outliers"]["سن"]["iqr"]["indices"] == [29]
    assert data["correlation"]["pearson"]["columns"][0] == "سن"


def test_format_number():
    assert format_number(1234567.891) == "1,234,567.89"
    assert format_number(42.0) == "42"
    assert format_number(None) == "—"
    assert format_number(-0.5) == "-0.5"
