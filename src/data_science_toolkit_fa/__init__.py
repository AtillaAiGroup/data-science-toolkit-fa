"""data-science-toolkit-fa — EDA toolkit for CSV data, Persian-first.

Column profiling (types, missing share, cardinality, numeric
statistics), missing-value and outlier detection (IQR + z-score),
Pearson/Spearman correlation matrices, Jalali date parsing/conversion
and Persian-digit normalisation, with Persian Markdown/HTML report
generation.  Zero runtime dependencies — standard library only.

Honest scope: this is a lightweight exploratory-analysis sample, not
a pandas replacement and not a modelling pipeline.  The production
AtillAI data/AI services live at https://atillai.ir.

>>> from data_science_toolkit_fa import analyze_dataset, load_csv_text, SAMPLE_CSV
>>> fieldnames, rows = load_csv_text(SAMPLE_CSV)  # synthetic demo data
>>> result = analyze_dataset(fieldnames, rows)
>>> result.profile.row_count
60
>>> result.profile.column("تاریخ_ثبت‌نام").kind
'jalali_date'
"""

from .analysis import AnalysisResult, analyze_dataset
from .correlation import (
    CorrelationMatrix,
    correlation_matrix,
    pearson,
    spearman,
    strongest_pairs,
)
from .jalali import (
    format_jalali_date,
    from_gregorian_date,
    gregorian_to_jalali,
    is_leap_jalali_year,
    is_valid_jalali_date,
    jalali_to_gregorian,
    parse_jalali_date,
    to_gregorian_date,
)
from .normalize import (
    is_missing,
    normalize_digits,
    normalize_number_text,
    parse_number,
    to_persian_digits,
)
from .outliers import OutlierReport, iqr_outliers, zscore_outliers
from .profile import (
    ColumnProfile,
    DatasetProfile,
    load_csv_text,
    numeric_values,
    profile_column,
    profile_dataset,
    quantile,
)
from .report import format_number, to_html, to_json, to_markdown
from .sample import SAMPLE_COLUMNS, SAMPLE_CSV, generate_sample_csv, generate_sample_rows

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "analyze_dataset",
    "AnalysisResult",
    "load_csv_text",
    "profile_dataset",
    "profile_column",
    "ColumnProfile",
    "DatasetProfile",
    "numeric_values",
    "quantile",
    "iqr_outliers",
    "zscore_outliers",
    "OutlierReport",
    "pearson",
    "spearman",
    "correlation_matrix",
    "CorrelationMatrix",
    "strongest_pairs",
    "parse_jalali_date",
    "format_jalali_date",
    "jalali_to_gregorian",
    "gregorian_to_jalali",
    "to_gregorian_date",
    "from_gregorian_date",
    "is_valid_jalali_date",
    "is_leap_jalali_year",
    "normalize_digits",
    "to_persian_digits",
    "normalize_number_text",
    "parse_number",
    "is_missing",
    "to_markdown",
    "to_html",
    "to_json",
    "format_number",
    "SAMPLE_CSV",
    "SAMPLE_COLUMNS",
    "generate_sample_csv",
    "generate_sample_rows",
]
