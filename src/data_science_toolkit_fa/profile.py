"""CSV loading and column profiling (the EDA core).

A dataset is held as plain ``list[dict[str, str]]`` rows — exactly what
the :mod:`csv` module produces — so there is no dataframe dependency.
:func:`profile_dataset` infers a type per column and computes the
statistics an analyst checks first: missing share, cardinality, and
for numeric columns mean/median/sample-std/quartiles/skewness.

Conventions (documented because they differ between tools):

* standard deviation is the *sample* std (``ddof=1``), ``None`` for
  fewer than two values;
* quartiles use linear interpolation between closest ranks (the
  NumPy/pandas default, "type 7");
* skewness is the moment coefficient ``g1 = m3 / m2**1.5``;
* a column is numeric only when *every* non-missing cell parses as a
  number (Persian digits included) — one stray word makes it text,
  and the report says so instead of silently dropping the cell.
"""

from __future__ import annotations

import csv
import io
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from .jalali import parse_jalali_date
from .normalize import is_missing, normalize_digits, parse_number

__all__ = [
    "ColumnProfile",
    "DatasetProfile",
    "load_csv_text",
    "profile_dataset",
    "profile_column",
    "numeric_values",
    "quantile",
]

#: Column kinds reported by the profiler.
ColumnKind = str  # "integer" | "numeric" | "jalali_date" | "gregorian_date"
#                 | "boolean" | "categorical" | "text" | "empty"

_BOOLEAN_TOKENS = frozenset(
    {"true", "false", "yes", "no", "بله", "خیر", "درست", "نادرست"}
)
_GREGORIAN_RE = re.compile(r"^\s*(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*$")

#: A non-numeric column counts as categorical (rather than free text)
#: when it has at most this many distinct values and they cover at
#: most 60% of the non-missing rows (i.e. values actually repeat).
_CATEGORICAL_MAX_UNIQUE = 20
_CATEGORICAL_MAX_RATIO = 0.6


@dataclass
class ColumnProfile:
    """Profile of one CSV column.  Numeric fields are ``None`` for
    non-numeric columns (never guessed)."""

    name: str
    kind: ColumnKind
    count: int  # total rows
    missing: int
    unique: int  # distinct non-missing values (raw text)
    top_values: list[tuple[str, int]] = field(default_factory=list)
    mean: float | None = None
    median: float | None = None
    std: float | None = None
    minimum: float | None = None
    maximum: float | None = None
    q1: float | None = None
    q3: float | None = None
    skewness: float | None = None
    date_min: str | None = None  # ISO-ish, for date columns
    date_max: str | None = None

    @property
    def present(self) -> int:
        """Number of non-missing cells."""
        return self.count - self.missing

    @property
    def missing_pct(self) -> float:
        """Missing share in percent (0–100); 0.0 for an empty dataset."""
        return 100.0 * self.missing / self.count if self.count else 0.0

    @property
    def is_numeric(self) -> bool:
        return self.kind in ("integer", "numeric")

    def to_dict(self) -> dict:
        """JSON-serialisable view (floats rounded to 6 decimals)."""
        data = {
            "name": self.name,
            "kind": self.kind,
            "count": self.count,
            "missing": self.missing,
            "missing_pct": round(self.missing_pct, 4),
            "unique": self.unique,
            "top_values": [
                {"value": value, "count": n} for value, n in self.top_values
            ],
        }
        for key in ("mean", "median", "std", "minimum", "maximum",
                    "q1", "q3", "skewness"):
            value = getattr(self, key)
            data[key] = None if value is None else round(value, 6)
        data["date_min"] = self.date_min
        data["date_max"] = self.date_max
        return data


@dataclass
class DatasetProfile:
    """Profile of a whole CSV dataset."""

    columns: list[ColumnProfile]
    row_count: int
    duplicate_rows: int = 0

    @property
    def column_count(self) -> int:
        return len(self.columns)

    @property
    def numeric_columns(self) -> list[ColumnProfile]:
        return [c for c in self.columns if c.is_numeric]

    @property
    def total_missing(self) -> int:
        return sum(c.missing for c in self.columns)

    @property
    def missing_pct(self) -> float:
        """Missing share over all cells, in percent."""
        cells = self.row_count * self.column_count
        return 100.0 * self.total_missing / cells if cells else 0.0

    def column(self, name: str) -> ColumnProfile:
        """Look a column up by name (raises :class:`KeyError`)."""
        for col in self.columns:
            if col.name == name:
                return col
        raise KeyError(name)

    def to_dict(self) -> dict:
        return {
            "row_count": self.row_count,
            "column_count": self.column_count,
            "duplicate_rows": self.duplicate_rows,
            "total_missing": self.total_missing,
            "missing_pct": round(self.missing_pct, 4),
            "columns": [c.to_dict() for c in self.columns],
        }


def load_csv_text(text: str) -> tuple[list[str], list[dict[str, str]]]:
    """Parse CSV text into ``(fieldnames, rows)``.

    The delimiter is sniffed among ``,`` ``;`` tab and ``|`` (Persian
    Excel exports often use ``;``); a UTF-8 BOM is tolerated.  Short
    rows are padded with empty (missing) cells and extra cells are
    dropped, so ragged input profiles instead of crashing.  Duplicate
    header names are disambiguated as ``name``, ``name.1``, …
    """
    text = text.lstrip("﻿")
    if not text.strip():
        return [], []
    # Delimiter = whichever candidate appears most in the header line
    # (csv.Sniffer is unreliable on tiny/ragged inputs); comma wins ties.
    header_line = text.splitlines()[0] if text.splitlines() else ""
    delimiter = max(",;\t|", key=lambda candidate: header_line.count(candidate))
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return [], []
    header, body = rows[0], rows[1:]
    fieldnames: list[str] = []
    seen: Counter[str] = Counter()
    for raw in header:
        name = raw.strip() or f"column_{len(fieldnames) + 1}"
        seen[name] += 1
        fieldnames.append(name if seen[name] == 1 else f"{name}.{seen[name] - 1}")
    records: list[dict[str, str]] = []
    for row in body:
        padded = (row + [""] * len(fieldnames))[: len(fieldnames)]
        records.append(dict(zip(fieldnames, padded)))
    return fieldnames, records


def numeric_values(
    rows: list[dict[str, str]], column: str
) -> list[float | None]:
    """Parsed numeric value per row (``None`` = missing/unparseable).

    Row order is preserved, which is what pairwise correlation and
    outlier row-index reporting rely on.
    """
    return [parse_number(row.get(column, "")) for row in rows]


def quantile(sorted_values: list[float], q: float) -> float:
    """Quantile of pre-sorted values, linear interpolation (type 7).

    >>> quantile([1.0, 2.0, 3.0, 4.0], 0.25)
    1.75
    """
    if not sorted_values:
        raise ValueError("quantile of empty data")
    if len(sorted_values) == 1:
        return sorted_values[0]
    pos = q * (len(sorted_values) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[int(pos)]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def _parse_gregorian(text: str) -> date | None:
    match = _GREGORIAN_RE.match(normalize_digits(text))
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    if not 1900 <= year <= 2100:
        return None
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _infer_kind(present: list[str]) -> ColumnKind:
    """Infer a column kind from its non-missing raw values."""
    if not present:
        return "empty"
    numbers = [parse_number(value) for value in present]
    if all(value is not None for value in numbers):
        return (
            "integer"
            if all(float(value).is_integer() for value in numbers if value is not None)
            else "numeric"
        )
    # Jalali years in real data sit well below Gregorian ones; requiring
    # a plausible Jalali year keeps 2024-03-20 from being read as Jalali.
    jalali = [parse_jalali_date(value) for value in present]
    if all(d is not None and 1200 <= d[0] <= 1500 for d in jalali):
        return "jalali_date"
    if all(_parse_gregorian(value) is not None for value in present):
        return "gregorian_date"
    if all(value.strip().lower() in _BOOLEAN_TOKENS for value in present):
        return "boolean"
    unique = len(set(present))
    if unique <= _CATEGORICAL_MAX_UNIQUE and unique / len(present) <= _CATEGORICAL_MAX_RATIO:
        return "categorical"
    return "text"


def profile_column(name: str, values: list[str], *, top_n: int = 5) -> ColumnProfile:
    """Profile one column given its raw cell values (one per row)."""
    present = [value.strip() for value in values if not is_missing(value)]
    kind = _infer_kind(present)
    counter = Counter(present)
    profile = ColumnProfile(
        name=name,
        kind=kind,
        count=len(values),
        missing=len(values) - len(present),
        unique=len(counter),
        top_values=counter.most_common(top_n),
    )
    if kind in ("integer", "numeric"):
        numbers = sorted(
            value for value in (parse_number(v) for v in present) if value is not None
        )
        n = len(numbers)
        profile.mean = sum(numbers) / n
        profile.median = quantile(numbers, 0.5)
        profile.q1 = quantile(numbers, 0.25)
        profile.q3 = quantile(numbers, 0.75)
        profile.minimum = numbers[0]
        profile.maximum = numbers[-1]
        if n >= 2:
            variance = sum((x - profile.mean) ** 2 for x in numbers) / (n - 1)
            profile.std = math.sqrt(variance)
        m2 = sum((x - profile.mean) ** 2 for x in numbers) / n
        if m2 > 0:
            m3 = sum((x - profile.mean) ** 3 for x in numbers) / n
            profile.skewness = m3 / m2**1.5
        else:
            profile.skewness = 0.0
    elif kind == "jalali_date":
        dates = sorted(
            d for d in (parse_jalali_date(v) for v in present) if d is not None
        )
        profile.date_min = "%04d-%02d-%02d" % dates[0]
        profile.date_max = "%04d-%02d-%02d" % dates[-1]
    elif kind == "gregorian_date":
        dates = sorted(
            d for d in (_parse_gregorian(v) for v in present) if d is not None
        )
        profile.date_min = dates[0].isoformat()
        profile.date_max = dates[-1].isoformat()
    return profile


def profile_dataset(
    fieldnames: list[str], rows: list[dict[str, str]], *, top_n: int = 5
) -> DatasetProfile:
    """Profile every column of a parsed CSV dataset."""
    columns = [
        profile_column(name, [row.get(name, "") for row in rows], top_n=top_n)
        for name in fieldnames
    ]
    seen: set[tuple[str, ...]] = set()
    duplicates = 0
    for row in rows:
        key = tuple(row.get(name, "") for name in fieldnames)
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
    return DatasetProfile(
        columns=columns, row_count=len(rows), duplicate_rows=duplicates
    )
