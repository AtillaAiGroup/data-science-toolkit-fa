"""Outlier detection: Tukey IQR fences and z-scores.

Both detectors report *which rows* are flagged (0-based row indices
into the dataset, header excluded) together with the thresholds used,
so a finding can always be traced back to the raw CSV.  Nothing is
removed or imputed — flagging is where an honest EDA tool stops.

>>> report = iqr_outliers([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100])
>>> report.indices, report.upper_fence
([10], 16.0)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from .profile import quantile

__all__ = ["OutlierReport", "iqr_outliers", "zscore_outliers"]


@dataclass
class OutlierReport:
    """Result of one outlier detector over one numeric column."""

    method: str  # "iqr" | "zscore"
    indices: list[int] = field(default_factory=list)  # 0-based row indices
    values: list[float] = field(default_factory=list)  # flagged values
    lower_fence: float | None = None  # IQR only
    upper_fence: float | None = None  # IQR only
    threshold: float | None = None  # z-score only
    n: int = 0  # non-missing values examined

    @property
    def count(self) -> int:
        return len(self.indices)

    @property
    def pct(self) -> float:
        """Flagged share of examined values, in percent."""
        return 100.0 * self.count / self.n if self.n else 0.0

    def to_dict(self) -> dict:
        return {
            "method": self.method,
            "count": self.count,
            "pct": round(self.pct, 4),
            "n": self.n,
            "indices": self.indices,
            "values": [round(v, 6) for v in self.values],
            "lower_fence": (
                None if self.lower_fence is None else round(self.lower_fence, 6)
            ),
            "upper_fence": (
                None if self.upper_fence is None else round(self.upper_fence, 6)
            ),
            "threshold": self.threshold,
        }


def _present(values: list[float | None]) -> list[tuple[int, float]]:
    return [(i, v) for i, v in enumerate(values) if v is not None]


def iqr_outliers(
    values: list[float | None], *, k: float = 1.5
) -> OutlierReport:
    """Flag values outside ``[Q1 - k·IQR, Q3 + k·IQR]`` (Tukey fences).

    ``values`` may contain ``None`` for missing cells; indices in the
    report refer to positions in the original list.  With fewer than
    four present values no fence is meaningful and nothing is flagged.
    """
    present = _present(values)
    report = OutlierReport(method="iqr", n=len(present))
    if len(present) < 4:
        return report
    ordered = sorted(v for _, v in present)
    q1, q3 = quantile(ordered, 0.25), quantile(ordered, 0.75)
    iqr = q3 - q1
    report.lower_fence = q1 - k * iqr
    report.upper_fence = q3 + k * iqr
    for index, value in present:
        if value < report.lower_fence or value > report.upper_fence:
            report.indices.append(index)
            report.values.append(value)
    return report


def zscore_outliers(
    values: list[float | None], *, threshold: float = 3.0
) -> OutlierReport:
    """Flag values whose |z-score| exceeds ``threshold``.

    Uses the population mean/std of the present values (the classic
    z-score definition).  Note the known masking effect: a single huge
    value inflates the std and can hide itself in small samples — the
    report therefore always shows ``n`` alongside the flags, and the
    IQR detector is the safer default for small columns.
    """
    present = _present(values)
    report = OutlierReport(method="zscore", threshold=threshold, n=len(present))
    if len(present) < 2:
        return report
    mean = sum(v for _, v in present) / len(present)
    variance = sum((v - mean) ** 2 for _, v in present) / len(present)
    std = math.sqrt(variance)
    if std == 0:
        return report
    for index, value in present:
        if abs((value - mean) / std) > threshold:
            report.indices.append(index)
            report.values.append(value)
    return report
