#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg from a real demo run.

Style: mint/teal analytics dashboard, clean sans, heatmap-led layout.
Every number is measured by running ``analyze_dataset`` on the bundled
SYNTHETIC sample CSV in this process; only English display labels for
the Persian column/city names are hard-coded.

Usage (matplotlib is a figures-only dependency, not a runtime one):
    pip install -e ".[figures]"
    python scripts/make_figures.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from data_science_toolkit_fa import SAMPLE_CSV, analyze_dataset, load_csv_text

OUT = ROOT / "docs" / "assets"
INK, TEAL, CYAN, MINT, BG, MUTED = (
    "#0c2b2e", "#0e7c86", "#22b8cf", "#e6f6f3", "#f4fbf9", "#5b7a7d")
COL_LABEL = {"سن": "Age", "سابقه_کار_سال": "Experience",
             "درآمد_ماهانه_تومان": "Income",
             "امتیاز_رضایت": "Satisfaction", "شهر": "City",
             "تاریخ_ثبت‌نام": "Jalali signup date", "فعال": "Active"}
CITY_LABEL = {"تهران": "Tehran", "تبریز": "Tabriz", "مشهد": "Mashhad",
              "اصفهان": "Isfahan", "شیراز": "Shiraz"}


def style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "text.color": INK, "axes.edgecolor": "#bcd9d4",
        "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": INK,
        "svg.fonttype": "none", "figure.facecolor": BG,
        "axes.facecolor": "white", "savefig.facecolor": BG,
    })


def results(result) -> None:
    p = result.profile
    fig = plt.figure(figsize=(12, 4.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, 1.0, 1.0],
                          left=0.065, right=0.975, top=0.79, bottom=0.17,
                          wspace=0.40)
    fig.text(0.045, 0.93, "Synthetic Persian CSV — measured EDA output",
             fontsize=15, fontweight="bold", color=TEAL)
    fig.text(0.045, 0.875,
             f"{p.row_count} rows × {p.column_count} columns · "
             f"{p.total_missing} missing cells ({p.missing_pct:.2f}%) · "
             f"{p.duplicate_rows} duplicate rows · synthetic demo data",
             fontsize=9.5, color=MUTED)

    # --- Spearman heatmap (rank correlation survives the planted outliers) ---
    ax = fig.add_subplot(gs[0])
    cols = result.spearman.columns
    mat = [[result.spearman.get(a, b) for b in cols] for a in cols]
    cmap = LinearSegmentedColormap.from_list(
        "teal", ["#f2c14e", "#ffffff", TEAL])
    ax.imshow(mat, cmap=cmap, vmin=-1, vmax=1)
    labels = [COL_LABEL.get(c, c) for c in cols]
    ax.set_xticks(range(len(cols)), labels, rotation=24, ha="left", fontsize=8.8)
    ax.set_yticks(range(len(cols)), labels, fontsize=8.8)
    for i, row in enumerate(mat):
        for j, v in enumerate(row):
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=10,
                    fontweight="bold",
                    color="white" if abs(v) > 0.62 else INK)
    ax.set_title("Spearman correlation (pairwise-complete)", fontsize=11,
                 loc="left", color=TEAL, fontweight="bold")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)

    # --- missing share + IQR outliers per column ---
    ax = fig.add_subplot(gs[1])
    cols_p = sorted(p.columns, key=lambda c: c.missing_pct)
    bars = ax.barh([COL_LABEL.get(c.name, c.name) for c in cols_p],
                   [c.missing_pct for c in cols_p], color=CYAN, height=0.58)
    for bar, c in zip(bars, cols_p):
        n_out = len(result.outliers.get(c.name, {}).get("iqr", []).indices) \
            if c.name in result.outliers else 0
        ax.text(c.missing_pct + 0.18, bar.get_y() + bar.get_height() / 2,
                f"{c.missing_pct:.1f}%" + (f"  ·  {n_out} IQR outliers" if n_out else ""),
                va="center", fontsize=9)
    ax.set_xlim(0, max(c.missing_pct for c in cols_p) * 1.75 + 1)
    ax.set_xlabel("missing cells (%)", fontsize=9.5)
    ax.set_title("Data-quality scan", fontsize=11, loc="left",
                 color=TEAL, fontweight="bold")
    ax.grid(axis="x", color=MINT); ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)

    # --- city mix (categorical profile) ---
    ax = fig.add_subplot(gs[2])
    city = p.column("شهر")
    items = sorted(city.top_values, key=lambda kv: kv[1])
    bars = ax.barh([CITY_LABEL.get(k, k) for k, _ in items],
                   [v for _, v in items],
                   color=["#bfe8e2", "#8fd8d2", "#4fc3c7", "#1b9aaa", TEAL],
                   height=0.58)
    for bar, (_, v) in zip(bars, items):
        ax.text(v + 0.5, bar.get_y() + bar.get_height() / 2,
                f"{v} ({v / p.row_count:.0%})", va="center", fontsize=9.5)
    ax.set_xlim(0, max(v for _, v in items) * 1.32)
    ax.set_xlabel("rows", fontsize=9.5)
    ax.set_title("City column profile", fontsize=11, loc="left",
                 color=TEAL, fontweight="bold")
    ax.grid(axis="x", color=MINT); ax.set_axisbelow(True)
    ax.tick_params(labelsize=9.5)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)

    fig.savefig(OUT / "results.svg")
    plt.close(fig)


def architecture(result) -> None:
    p = result.profile
    kinds = sorted({c.kind for c in p.columns})
    n_out = sum(len(v["iqr"].indices) for v in result.outliers.values())
    fig, ax = plt.subplots(figsize=(12, 3.7))
    ax.set_axis_off(); ax.set_xlim(0, 12); ax.set_ylim(0, 3.7)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
    ax.text(0.15, 3.42, "From a Persian CSV to an EDA report",
            fontsize=15, fontweight="bold", color=TEAL)
    ax.text(0.15, 3.08, "Persian digits, Jalali dates and Excel-style "
            "delimiters are normalised before any statistic is computed.",
            fontsize=9.5, color=MUTED)
    steps = [
        ("CSV in", "delimiter sniffed\n, ; tab |  ·  BOM ok"),
        ("Normalise", "Persian/Arabic digits\nthousands · decimal · %"),
        ("Profile", f"{p.row_count}×{p.column_count} sample\n{len(kinds)} column kinds"),
        ("Quality scan", f"{p.total_missing} missing cells\n{n_out} IQR outliers"),
        ("Correlate", "Pearson + Spearman\npairwise-complete"),
        ("Report", "Persian Markdown\nHTML · JSON · RTL web"),
    ]
    w, gap, y, h = 1.72, 0.24, 0.75, 1.75
    for i, (title, sub) in enumerate(steps):
        x = 0.15 + i * (w + gap)
        last = i == len(steps) - 1
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.22",
            fc=TEAL if last else "white", ec=CYAN, lw=1.6))
        ax.text(x + w / 2, y + h - 0.42, title, ha="center", va="center",
                fontsize=10.5, fontweight="bold",
                color="white" if last else TEAL)
        ax.text(x + w / 2, y + 0.52, sub, ha="center", va="center",
                fontsize=8.6, color="#d9f2ee" if last else MUTED)
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch(
                (x + w + 0.02, y + h / 2), (x + w + gap - 0.02, y + h / 2),
                arrowstyle="-|>", mutation_scale=14, color=TEAL, lw=1.8))
    ax.text(0.15, 0.38, "Modules: normalize.py · jalali.py → profile.py → "
            "outliers.py + correlation.py → report.py / web.py   ·   zero dependencies",
            fontsize=9, color=MUTED, family="monospace")
    fig.savefig(OUT / "architecture.svg")
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    style()
    fieldnames, rows = load_csv_text(SAMPLE_CSV)
    result = analyze_dataset(fieldnames, rows)
    results(result)
    architecture(result)
    p = result.profile
    print(f"rows={p.row_count} cols={p.column_count} missing={p.total_missing} "
          f"spearman_age_exp={result.spearman.get('سن', 'سابقه_کار_سال'):.3f}")
    print(f"wrote {OUT}/results.svg and {OUT}/architecture.svg")


if __name__ == "__main__":
    main()
