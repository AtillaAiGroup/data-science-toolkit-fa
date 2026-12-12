"""One-call EDA: profile + outliers + correlations for a dataset."""

from __future__ import annotations

from dataclasses import dataclass, field

from .correlation import CorrelationMatrix, correlation_matrix
from .outliers import OutlierReport, iqr_outliers, zscore_outliers
from .profile import DatasetProfile, numeric_values, profile_dataset

__all__ = ["AnalysisResult", "analyze_dataset"]


@dataclass
class AnalysisResult:
    """Everything the reports render, computed once."""

    profile: DatasetProfile
    outliers: dict[str, dict[str, OutlierReport]] = field(default_factory=dict)
    pearson: CorrelationMatrix | None = None
    spearman: CorrelationMatrix | None = None

    def to_dict(self) -> dict:
        return {
            "profile": self.profile.to_dict(),
            "outliers": {
                column: {method: report.to_dict() for method, report in reports.items()}
                for column, reports in self.outliers.items()
            },
            "correlation": {
                "pearson": None if self.pearson is None else self.pearson.to_dict(),
                "spearman": None if self.spearman is None else self.spearman.to_dict(),
            },
        }


def analyze_dataset(
    fieldnames: list[str],
    rows: list[dict[str, str]],
    *,
    zscore_threshold: float = 3.0,
    iqr_k: float = 1.5,
) -> AnalysisResult:
    """Profile a parsed CSV and run both outlier detectors plus
    Pearson/Spearman correlation over its numeric columns."""
    profile = profile_dataset(fieldnames, rows)
    series = {
        column.name: numeric_values(rows, column.name)
        for column in profile.numeric_columns
    }
    outliers = {
        name: {
            "iqr": iqr_outliers(values, k=iqr_k),
            "zscore": zscore_outliers(values, threshold=zscore_threshold),
        }
        for name, values in series.items()
    }
    pearson = correlation_matrix(series, method="pearson") if len(series) >= 2 else None
    spearman = (
        correlation_matrix(series, method="spearman") if len(series) >= 2 else None
    )
    return AnalysisResult(
        profile=profile, outliers=outliers, pearson=pearson, spearman=spearman
    )
