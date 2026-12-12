"""Persian EDA report rendering: Markdown, standalone HTML, JSON.

The Markdown and HTML reports are Persian-first (the audience is
Iranian analysts) with the statistical terms kept recognisable.
Numbers are rendered with ASCII digits and thousands separators so
they can be copied back into code; column names are shown verbatim.
"""

from __future__ import annotations

import html
import json

from .analysis import AnalysisResult
from .correlation import CorrelationMatrix, strongest_pairs
from .profile import ColumnProfile

__all__ = ["to_json", "to_markdown", "to_html", "format_number"]

_KIND_FA = {
    "integer": "عدد صحیح",
    "numeric": "عددی",
    "jalali_date": "تاریخ جلالی",
    "gregorian_date": "تاریخ میلادی",
    "boolean": "بولی",
    "categorical": "دسته‌ای",
    "text": "متن",
    "empty": "خالی",
}


def format_number(value: float | None, *, digits: int = 2) -> str:
    """Human number: thousands separators, trimmed trailing zeros.

    >>> format_number(1234567.891), format_number(42.0), format_number(None)
    ('1,234,567.89', '42', '—')
    """
    if value is None:
        return "—"
    text = f"{value:,.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def to_json(result: AnalysisResult) -> str:
    """Full analysis as JSON (``ensure_ascii=False`` keeps Persian)."""
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)


def _column_row_md(column: ColumnProfile) -> str:
    top = "، ".join(f"{value} ({n})" for value, n in column.top_values[:3])
    if column.is_numeric:
        detail = (
            f"میانگین {format_number(column.mean)}، میانه "
            f"{format_number(column.median)}، انحراف معیار "
            f"{format_number(column.std)}، بازه "
            f"{format_number(column.minimum)} تا {format_number(column.maximum)}"
        )
    elif column.date_min:
        detail = f"از {column.date_min} تا {column.date_max}"
    else:
        detail = top or "—"
    return (
        f"| {column.name} | {_KIND_FA.get(column.kind, column.kind)} "
        f"| {column.present} | {column.missing} ({column.missing_pct:.1f}٪) "
        f"| {column.unique} | {detail} |"
    )


def _matrix_md(matrix: CorrelationMatrix) -> list[str]:
    lines = [
        "| ستون | " + " | ".join(matrix.columns) + " |",
        "|---|" + "---:|" * len(matrix.columns),
    ]
    for name, row in zip(matrix.columns, matrix.values):
        cells = " | ".join("—" if v is None else f"{v:.2f}" for v in row)
        lines.append(f"| {name} | {cells} |")
    return lines


def to_markdown(result: AnalysisResult, *, title: str = "گزارش تحلیل اکتشافی داده") -> str:
    """Render the analysis as a Persian Markdown report."""
    profile = result.profile
    lines = [
        f"# {title}",
        "",
        f"- تعداد ردیف: **{profile.row_count}**",
        f"- تعداد ستون: **{profile.column_count}**",
        f"- سلول‌های گمشده: **{profile.total_missing}** "
        f"({profile.missing_pct:.1f}٪ از کل سلول‌ها)",
        f"- ردیف‌های تکراری: **{profile.duplicate_rows}**",
        "",
        "## پروفایل ستون‌ها",
        "",
        "| ستون | نوع | موجود | گمشده | یکتا | جزئیات |",
        "|---|---|---:|---:|---:|---|",
    ]
    lines.extend(_column_row_md(column) for column in profile.columns)

    numeric = profile.numeric_columns
    if numeric:
        lines += [
            "",
            "## آمار توصیفی ستون‌های عددی",
            "",
            "| ستون | میانگین | میانه | انحراف معیار | کمینه | چارک اول | چارک سوم | بیشینه | چولگی |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for column in numeric:
            lines.append(
                f"| {column.name} | {format_number(column.mean)} "
                f"| {format_number(column.median)} | {format_number(column.std)} "
                f"| {format_number(column.minimum)} | {format_number(column.q1)} "
                f"| {format_number(column.q3)} | {format_number(column.maximum)} "
                f"| {format_number(column.skewness)} |"
            )

    if result.outliers:
        lines += ["", "## داده‌های پرت", ""]
        for name, reports in result.outliers.items():
            iqr, zscore = reports["iqr"], reports["zscore"]
            lines.append(
                f"- **{name}**: روش IQR ‏{iqr.count} مقدار پرت "
                f"({iqr.pct:.1f}٪، حصار {format_number(iqr.lower_fence)} تا "
                f"{format_number(iqr.upper_fence)})؛ روش z-score ‏"
                f"{zscore.count} مقدار (|z| > {zscore.threshold:g})"
            )
            if iqr.indices:
                shown = "، ".join(
                    f"ردیف {index + 1}: {format_number(value)}"
                    for index, value in list(zip(iqr.indices, iqr.values))[:10]
                )
                lines.append(f"  - پرت‌های IQR: {shown}")

    for label, matrix in (("پیرسون", result.pearson), ("اسپیرمن", result.spearman)):
        if matrix is not None and len(matrix.columns) >= 2:
            lines += ["", f"## ماتریس همبستگی {label}", ""]
            lines.extend(_matrix_md(matrix))
            pairs = strongest_pairs(matrix, top_n=3)
            if pairs:
                lines += ["", "قوی‌ترین همبستگی‌ها:"]
                lines.extend(
                    f"- {a} ↔ {b}: ‏r = {r:.2f} (بر پایهٔ {n} ردیف کامل)"
                    for a, b, r, n in pairs
                )

    lines += [
        "",
        "---",
        "ساخته‌شده با [data-science-toolkit-fa](https://atillai.ir) — "
        "نمونهٔ متن‌باز AtillAI؛ نسخهٔ تولیدی تحلیل داده در atillai.ir.",
    ]
    return "\n".join(lines)


_HTML_CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Tahoma,'Segoe UI',sans-serif;
background:#fff7f0;color:#222;line-height:1.9}
header{background:#fff;border-bottom:3px solid #f97316;padding:18px 24px}
header h1{margin:0;font-size:22px;color:#ea580c}
header p{margin:4px 0 0;color:#666;font-size:14px}
main{max-width:1020px;margin:24px auto;padding:0 16px 40px}
.card{background:#fff;border:1px solid #fed7aa;border-radius:14px;
padding:20px;margin-bottom:20px;box-shadow:0 2px 10px rgba(249,115,22,.08);
overflow-x:auto}
h2{color:#ea580c;font-size:18px;margin-top:0}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{border-bottom:1px solid #ffedd5;padding:7px 8px;text-align:right;
white-space:nowrap}
th{color:#ea580c}
.num{direction:ltr;unicode-bidi:embed}
footer{text-align:center;color:#999;font-size:13px;padding:16px}
a{color:#ea580c}
"""


def _esc(value: object) -> str:
    return html.escape("—" if value is None else str(value))


def _matrix_html(matrix: CorrelationMatrix) -> str:
    head = "".join(f"<th>{_esc(name)}</th>" for name in matrix.columns)
    rows = []
    for name, row in zip(matrix.columns, matrix.values):
        cells = "".join(
            f'<td class="num">{"—" if v is None else f"{v:.2f}"}</td>' for v in row
        )
        rows.append(f"<tr><th>{_esc(name)}</th>{cells}</tr>")
    return f"<table><tr><th>ستون</th>{head}</tr>{''.join(rows)}</table>"


def report_body_html(result: AnalysisResult) -> str:
    """Report body fragment (shared by the standalone page and web UI)."""
    profile = result.profile
    parts = [
        '<div class="card"><h2>خلاصه</h2><ul>'
        f"<li>تعداد ردیف: <b>{profile.row_count}</b></li>"
        f"<li>تعداد ستون: <b>{profile.column_count}</b></li>"
        f"<li>سلول‌های گمشده: <b>{profile.total_missing}</b> "
        f"({profile.missing_pct:.1f}٪)</li>"
        f"<li>ردیف‌های تکراری: <b>{profile.duplicate_rows}</b></li>"
        "</ul></div>"
    ]
    rows = []
    for column in profile.columns:
        if column.is_numeric:
            detail = (
                f"میانگین {format_number(column.mean)}، میانه "
                f"{format_number(column.median)}، انحراف معیار "
                f"{format_number(column.std)}"
            )
        elif column.date_min:
            detail = f"از {column.date_min} تا {column.date_max}"
        else:
            detail = "، ".join(
                f"{value} ({n})" for value, n in column.top_values[:3]
            )
        rows.append(
            f"<tr><td>{_esc(column.name)}</td>"
            f"<td>{_esc(_KIND_FA.get(column.kind, column.kind))}</td>"
            f'<td class="num">{column.present}</td>'
            f'<td class="num">{column.missing} ({column.missing_pct:.1f}٪)</td>'
            f'<td class="num">{column.unique}</td>'
            f"<td>{_esc(detail)}</td></tr>"
        )
    parts.append(
        '<div class="card"><h2>پروفایل ستون‌ها</h2><table>'
        "<tr><th>ستون</th><th>نوع</th><th>موجود</th><th>گمشده</th>"
        "<th>یکتا</th><th>جزئیات</th></tr>" + "".join(rows) + "</table></div>"
    )
    if result.outliers:
        items = []
        for name, reports in result.outliers.items():
            iqr, zscore = reports["iqr"], reports["zscore"]
            items.append(
                f"<li><b>{_esc(name)}</b>: ‏IQR ‏{iqr.count} پرت "
                f"({iqr.pct:.1f}٪)، z-score ‏{zscore.count} پرت</li>"
            )
        parts.append(
            '<div class="card"><h2>داده‌های پرت</h2><ul>'
            + "".join(items)
            + "</ul></div>"
        )
    for label, matrix in (("پیرسون", result.pearson), ("اسپیرمن", result.spearman)):
        if matrix is not None and len(matrix.columns) >= 2:
            parts.append(
                f'<div class="card"><h2>ماتریس همبستگی {label}</h2>'
                + _matrix_html(matrix)
                + "</div>"
            )
    return "\n".join(parts)


def to_html(result: AnalysisResult, *, title: str = "گزارش تحلیل اکتشافی داده") -> str:
    """Render a standalone Persian RTL HTML report (no external assets)."""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fa" dir="rtl">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{_esc(title)}</title>\n<style>{_HTML_CSS}</style>\n</head>\n<body>\n"
        f"<header><h1>{_esc(title)}</h1>"
        "<p>data-science-toolkit-fa — نمونهٔ متن‌باز "
        '<a href="https://atillai.ir">AtillAI</a></p></header>\n'
        f"<main>\n{report_body_html(result)}\n</main>\n"
        "<footer>نسخهٔ تولیدی تحلیل داده و هوش مصنوعی در "
        '<a href="https://atillai.ir">atillai.ir</a></footer>\n'
        "</body>\n</html>"
    )
