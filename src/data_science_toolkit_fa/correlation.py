"""Pearson and Spearman correlation, pairwise-complete.

Missing cells are handled by *pairwise deletion*: each pair uses the
rows where both values are present, and the matrix reports that
``n`` per pair so a correlation built on three rows is never mistaken
for one built on three thousand.

>>> pearson([1, 2, 3, 4], [1, 3, 2, 4])
0.8
>>> spearman([1, 2, 3], [10, 20, 15])
0.5
"""

from __future__ import annotations

import math
from dataclasses import dataclass

__all__ = [
    "CorrelationMatrix",
    "pearson",
    "spearman",
    "correlation_matrix",
    "strongest_pairs",
]


def _pairs(
    xs: list[float | None], ys: list[float | None]
) -> list[tuple[float, float]]:
    return [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]


def pearson(xs: list[float | None], ys: list[float | None]) -> float | None:
    """Pearson product-moment correlation, or ``None`` when undefined.

    Undefined means fewer than two complete pairs, or zero variance in
    either series (a constant column correlates with nothing).
    """
    pairs = _pairs(xs, ys)
    if len(pairs) < 2:
        return None
    mean_x = sum(x for x, _ in pairs) / len(pairs)
    mean_y = sum(y for _, y in pairs) / len(pairs)
    sxy = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
    sxx = sum((x - mean_x) ** 2 for x, _ in pairs)
    syy = sum((y - mean_y) ** 2 for _, y in pairs)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def _ranks(values: list[float]) -> list[float]:
    """Average (fractional) ranks, 1-based; ties share their mean rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def spearman(xs: list[float | None], ys: list[float | None]) -> float | None:
    """Spearman rank correlation (Pearson over average ranks)."""
    pairs = _pairs(xs, ys)
    if len(pairs) < 2:
        return None
    rank_x = _ranks([x for x, _ in pairs])
    rank_y = _ranks([y for _, y in pairs])
    return pearson(rank_x, rank_y)  # type: ignore[arg-type]


@dataclass
class CorrelationMatrix:
    """Square correlation matrix over named numeric columns."""

    columns: list[str]
    method: str  # "pearson" | "spearman"
    values: list[list[float | None]]  # values[i][j]
    counts: list[list[int]]  # complete pairs behind values[i][j]

    def get(self, a: str, b: str) -> float | None:
        """Correlation between two columns by name."""
        return self.values[self.columns.index(a)][self.columns.index(b)]

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "columns": self.columns,
            "values": [
                [None if v is None else round(v, 6) for v in row]
                for row in self.values
            ],
            "counts": self.counts,
        }


def correlation_matrix(
    series: dict[str, list[float | None]], *, method: str = "pearson"
) -> CorrelationMatrix:
    """Build the full matrix for ``{column_name: values}``.

    Column order follows the mapping's insertion order (i.e. CSV order
    when built from a profile).
    """
    if method not in ("pearson", "spearman"):
        raise ValueError(f"unknown correlation method: {method!r}")
    func = pearson if method == "pearson" else spearman
    columns = list(series)
    values: list[list[float | None]] = []
    counts: list[list[int]] = []
    for a in columns:
        row_values: list[float | None] = []
        row_counts: list[int] = []
        for b in columns:
            row_values.append(func(series[a], series[b]))
            row_counts.append(len(_pairs(series[a], series[b])))
        values.append(row_values)
        counts.append(row_counts)
    return CorrelationMatrix(
        columns=columns, method=method, values=values, counts=counts
    )


def strongest_pairs(
    matrix: CorrelationMatrix, *, top_n: int = 5
) -> list[tuple[str, str, float, int]]:
    """Strongest off-diagonal pairs as ``(a, b, r, n)``, |r| descending."""
    pairs: list[tuple[str, str, float, int]] = []
    for i, a in enumerate(matrix.columns):
        for j in range(i + 1, len(matrix.columns)):
            value = matrix.values[i][j]
            if value is not None:
                pairs.append((a, matrix.columns[j], value, matrix.counts[i][j]))
    pairs.sort(key=lambda item: abs(item[2]), reverse=True)
    return pairs[:top_n]
