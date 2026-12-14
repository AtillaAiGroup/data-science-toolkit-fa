# data-science-toolkit-fa 📊

**جعبه‌ابزار تحلیل اکتشافی داده (EDA) برای فایل‌های CSV فارسی — پروفایل
ستون‌ها، مقادیر گمشده و پرت، ماتریس همبستگی پیرسون/اسپیرمن، تاریخ
جلالی و نرمال‌سازی ارقام فارسی، با گزارش فارسی Markdown/HTML.**

**Exploratory data analysis toolkit for Persian CSV data — column
profiling, missing-value and outlier detection, Pearson/Spearman
correlation matrices, Jalali dates and Persian-digit normalisation,
with Persian Markdown/HTML reports.**

[![CI](https://github.com/AtillaAiGroup/data-science-toolkit-fa/actions/workflows/ci.yml/badge.svg)](https://github.com/AtillaAiGroup/data-science-toolkit-fa/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![AtillAI](https://img.shields.io/badge/by-AtillAI-orange)](https://atillai.ir)

![Measured EDA output on the bundled synthetic Persian CSV: Spearman correlation heatmap, missing-value and outlier scan, and city profile](docs/assets/results.svg)

![Architecture: CSV in, normalise Persian digits, profile columns, quality scan, correlate, render the report](docs/assets/architecture.svg)

*Figures are generated from a real run on the bundled **synthetic** sample
(60 rows × 7 columns) by
[`scripts/make_figures.py`](scripts/make_figures.py) — regenerate with
`pip install -e ".[figures]" && python scripts/make_figures.py`.*

---

## دامنهٔ صادقانهٔ این پروژه | Honest scope

> **فارسی:** این مخزن یک نمونهٔ سبک و متن‌باز برای **تحلیل اکتشافی**
> است، نه جایگزین pandas و نه خط لولهٔ مدل‌سازی: داده را پروفایل
> می‌کند، مشکلاتش (گمشده، پرت، تکراری) را نشان می‌دهد و همبستگی‌ها
> را حساب می‌کند — بعد از آن، تصمیم با تحلیل‌گر است. هیچ عدد
> بنچمارکی ادعا نمی‌شود؛ خروجی‌های زیر از اجرای واقعی روی دادهٔ
> نمونه به دست آمده‌اند و آن داده **مصنوعی (synthetic)** است: در کد
> با بذر ثابت تولید می‌شود و به هیچ شخص یا شرکت واقعی مربوط نیست.
> نسخهٔ تولیدی خدمات داده و هوش مصنوعی AtillAI در
> [atillai.ir](https://atillai.ir) ارائه می‌شود.
>
> **English:** This is a lightweight open-source sample for
> **exploratory** analysis — not a pandas replacement and not a
> modelling pipeline. It profiles your data, surfaces its problems
> (missing, outliers, duplicates) and computes correlations; the
> decisions after that are the analyst's. No benchmark figures are
> claimed; the outputs below are from actually running it on the
> bundled demo data, which is **synthetic** (generated in code from a
> fixed seed, describing no real people or company). The production
> AtillAI data/AI services live at [atillai.ir](https://atillai.ir).

## چه چیزی محاسبه می‌شود؟ | What is computed

| بخش / Area | جزئیات / Details |
|---|---|
| پروفایل ستون | نوع استنتاجی (عدد صحیح/عددی، تاریخ جلالی/میلادی، بولی، دسته‌ای، متن)، تعداد موجود/گمشده و درصد گمشده، تعداد مقادیر یکتا، پرتکرارترین مقادیر |
| آمار عددی | میانگین، میانه، انحراف معیار نمونه‌ای (ddof=1)، کمینه/بیشینه، چارک اول/سوم (درون‌یابی خطی، پیش‌فرض NumPy)، چولگی گشتاوری |
| مقادیر گمشده | سلول خالی و جای‌نگهدارهای رایج: `NA`، `null`، `-`، «نامشخص»، «ندارد» و… |
| داده‌های پرت | حصار توکی IQR ‏(Q1−1.5·IQR تا Q3+1.5·IQR) و z-score ‏(|z|>3) — با شمارهٔ ردیف و مقدار، بدون حذف یا جایگزینی |
| همبستگی | ماتریس پیرسون و اسپیرمن (رتبهٔ میانگین برای گره‌ها)، حذف زوجی مقادیر گمشده، با تعداد ردیف کامل هر زوج |
| تاریخ جلالی | پارس `1403/01/01` و `۱۴۰۳-۰۱-۰۱`، اعتبارسنجی با تقویم واقعی (کبیسه)، تبدیل جلالی⇄میلادی |
| ارقام فارسی | ارقام فارسی/عربی، جداکنندهٔ هزارگان `٬`، ممیز `٫` و درصد `٪` در سلول‌های عددی |
| گزارش | Markdown و HTML فارسی راست‌چین (سفید/نارنجی) + JSON کامل |

## نصب | Install

```bash
pip install git+https://github.com/AtillaAiGroup/data-science-toolkit-fa.git
# یا برای توسعه / or for development:
git clone https://github.com/AtillaAiGroup/data-science-toolkit-fa.git
cd data-science-toolkit-fa && pip install -e ".[dev]"
```

Python 3.10+، **بدون هیچ وابستگی زمان اجرا** (فقط کتابخانهٔ استاندارد).
Zero runtime dependencies — standard library only.

## استفاده | Usage

### خط فرمان | CLI

```bash
atillai-eda demo                                   # دادهٔ مصنوعی داخلی (Markdown)
atillai-eda demo --format json
atillai-eda profile data.csv --format md -o report.md
atillai-eda profile data.csv --format html -o report.html
cat data.csv | atillai-eda profile - --format json # stdin
atillai-eda sample --rows 200 -o synthetic.csv     # تولید دادهٔ مصنوعی نمایشی
atillai-eda convert-date 1403-01-01                # جلالی → میلادی
atillai-eda convert-date 2024-03-20 --from gregorian
atillai-eda serve --port 8000                      # رابط وب فارسی راست‌چین
```

جداکنندهٔ CSV از روی سطر سرستون تشخیص داده می‌شود (`,`، `;`، تب، `|`)؛
خروجی اکسل فارسی با `;` و BOM هم خوانده می‌شود.

### رابط وب | Web UI

`atillai-eda serve` یک صفحهٔ فارسی RTL سفید/نارنجی روی `http.server`
کتابخانهٔ استاندارد بالا می‌آورد: CSV را بچسبانید (پیش‌فرض، همان دادهٔ
مصنوعی نمایشی است) و پروفایل ستون‌ها، پرت‌ها و ماتریس‌های همبستگی را
ببینید. بدون فریم‌ورک و بدون دارایی خارجی.

### پایتون | Python API

```python
from data_science_toolkit_fa import (
    analyze_dataset, load_csv_text, to_markdown,
    jalali_to_gregorian, parse_number,
)

with open("data.csv", encoding="utf-8-sig") as fh:
    fieldnames, rows = load_csv_text(fh.read())

result = analyze_dataset(fieldnames, rows)
for column in result.profile.columns:
    print(column.name, column.kind, f"missing {column.missing_pct:.1f}%")
print("IQR outliers in سن:", result.outliers["سن"]["iqr"].indices)
print("Spearman سن/سابقه:", result.spearman.get("سن", "سابقه_کار_سال"))
print(to_markdown(result))                    # یا to_html / to_json

print(jalali_to_gregorian(1403, 1, 1))        # (2024, 3, 20)
print(parse_number("۱۲٬۵۰۰"))                  # 12500.0
```

## مثال | Example

دادهٔ نمونه: [`examples/sample_synthetic.csv`](examples/sample_synthetic.csv)
— ۶۰ ردیف **مصنوعی** با سرستون فارسی، تاریخ ثبت‌نام جلالی با ارقام
فارسی، چند سلول گمشده و چند مقدار پرت کاشته‌شده. خروجی واقعی
`atillai-eda demo` (کوتاه‌شده):

```markdown
# گزارش تحلیل اکتشافی داده

- تعداد ردیف: **60**
- تعداد ستون: **7**
- سلول‌های گمشده: **7** (1.7٪ از کل سلول‌ها)
- ردیف‌های تکراری: **0**

## پروفایل ستون‌ها

| ستون | نوع | موجود | گمشده | یکتا | جزئیات |
|---|---|---:|---:|---:|---|
| شهر | دسته‌ای | 60 | 0 (0.0٪) | 5 | تهران (25)، تبریز (14)، مشهد (9) |
| سن | عدد صحیح | 60 | 0 (0.0٪) | 28 | میانگین 36.55، میانه 34، انحراف معیار 13.91، بازه 19 تا 121 |
| درآمد_ماهانه_تومان | عدد صحیح | 56 | 4 (6.7٪) | 56 | میانگین 21,463,953.5، میانه 14,689,485.5، … |
| امتیاز_رضایت | عددی | 57 | 3 (5.0٪) | 22 | میانگین 3.75، میانه 3.8، انحراف معیار 0.7، بازه 2.5 تا 5 |
| تاریخ_ثبت‌نام | تاریخ جلالی | 60 | 0 (0.0٪) | 59 | از 1401-02-13 تا 1403-11-24 |
| فعال | بولی | 60 | 0 (0.0٪) | 2 | بله (47)، خیر (13) |

## داده‌های پرت

- **سن**: روش IQR ‏1 مقدار پرت (1.7٪، حصار 13.12 تا 58.12)؛ روش z-score ‏1 مقدار
  - پرت‌های IQR: ردیف 30: 121
- **درآمد_ماهانه_تومان**: روش IQR ‏2 مقدار پرت (3.6٪، …)؛ روش z-score ‏2 مقدار
  - پرت‌های IQR: ردیف 12: 209,070,848، ردیف 48: 130,677,414

قوی‌ترین همبستگی‌ها (اسپیرمن):
- سن ↔ سابقه_کار_سال: ‏r = 0.89 (بر پایهٔ 60 ردیف کامل)
- سابقه_کار_سال ↔ درآمد_ماهانه_تومان: ‏r = 0.72 (بر پایهٔ 56 ردیف کامل)
```

نکتهٔ آموزشی خودِ داده: همبستگی پیرسون سابقه/درآمد فقط 0.20 است، چون
دو درآمد پرت آن را می‌کشند؛ اسپیرمن (رتبه‌ای) 0.72 نشان می‌دهد. هر دو
ماتریس در گزارش می‌آیند تا این تفاوت دیده شود، نه پنهان.

## معماری | Architecture

```
CSV ──▶ normalize ──▶ profile ──▶ outliers (IQR/z) ─┐
        ارقام فارسی    نوع ستون،    correlation     ├─▶ Markdown / HTML / JSON / Web UI
        + jalali       گمشده، آمار  (Pearson/Spearman)┘
```

```
src/data_science_toolkit_fa/
├── normalize.py    # ارقام فارسی/عربی، جداکننده‌ها، درصد، توکن‌های گمشده
├── jalali.py       # تقویم جلالی: پارس، کبیسه، تبدیل جلالی⇄میلادی
├── profile.py      # خواندن CSV + پروفایل ستون و آمار توصیفی
├── outliers.py     # حصار IQR توکی و z-score (با شمارهٔ ردیف)
├── correlation.py  # پیرسون/اسپیرمن، حذف زوجی، ماتریس + قوی‌ترین زوج‌ها
├── analysis.py     # analyze_dataset: همهٔ موارد بالا در یک فراخوانی
├── report.py       # گزارش فارسی Markdown/HTML + JSON
├── cli.py          # atillai-eda profile|demo|sample|convert-date|serve
├── web.py          # رابط وب RTL با http.server (بدون وابستگی)
└── sample.py       # مولد دادهٔ مصنوعی نمایشی (برچسب‌خورده، بذر ثابت)
tests/              # ۵۳ تست pytest
examples/           # sample_synthetic.csv (مصنوعی)
```

## محدودیت‌ها | Limitations

- ستون فقط وقتی عددی/تاریخی شناخته می‌شود که **همهٔ** سلول‌های
  موجودش پارس شوند؛ یک کلمهٔ سرگردان، ستون را متنی می‌کند و گزارش
  همین را می‌گوید — سلولی بی‌صدا حذف نمی‌شود.
- تاریخ جلالی برای استنتاج نوع، سال ۱۲۰۰ تا ۱۵۰۰ می‌خواهد تا تاریخ
  میلادی اشتباهی جلالی خوانده نشود؛ تاریخ بدون سال چهاررقمی
  (`03/04/05`) حدس زده نمی‌شود.
- «دسته‌ای» یک هیوریستیک است (حداکثر ۲۰ مقدار یکتا و تکرار واقعی
  مقادیر)؛ ستون متنی با تکرار زیاد ممکن است دسته‌ای خوانده شود.
- z-score در نمونه‌های کوچک اثر پوشانندگی (masking) دارد: یک مقدار
  خیلی بزرگ انحراف معیار را باد می‌کند و ممکن است خودش را پنهان
  کند؛ برای همین هر دو روش و تعداد ردیف مبنا گزارش می‌شود.
- داده در حافظه نگه داشته می‌شود؛ برای فایل‌های چندمیلیون‌ردیفی
  ابزارهای ستونی (pandas/Polars) مناسب‌ترند.

A column is numeric/date only when *every* present cell parses — one
stray word makes it text, and the report says so. Jalali inference
requires a 1200–1500 year; ambiguous two-digit years are never
guessed. "Categorical" is a documented heuristic. z-scores can mask
themselves in small samples, which is why both detectors and their
``n`` are always reported. Data is held in memory.

## تست‌ها | Tests

```bash
pip install -e ".[dev]"
python -m pytest -q        # 53 tests
```

پوشش: نرمال‌سازی ارقام و درصد، تبدیل جلالی با تاریخ‌های شناخته‌شده
(۱۴۰۳-۰۱-۰۱ = 2024-03-20) و رفت‌وبرگشت ۴۰ ساله، آمار پروفایل با
مقادیر دست‌حساب‌شده، حصار IQR و z-score، همبستگی با مقادیر معلوم و
گره‌های رتبه‌ای، گزارش Markdown/HTML/JSON، CLI (فایل، stdin، demo،
تبدیل تاریخ) و رفت‌وبرگشت رابط وب. CI روی Python 3.10 تا 3.12 اجرا
می‌شود.

## نسخهٔ تولیدی | Production version

این نمونه لایهٔ اکتشافی است. برای تحلیل داده، داشبورد، مدل‌سازی و
هوش مصنوعی روی دادهٔ واقعی سازمانتان — نسخهٔ تولیدی و خدمات
AtillAI در [atillai.ir](https://atillai.ir) ارائه می‌شود.

This sample is the exploratory layer. For production data analysis,
dashboards, modelling and AI on your organisation's real data, see
AtillAI at [atillai.ir](https://atillai.ir).

## مجوز | License

MIT — © AtillAI. ساخته‌شده توسط [AtillAI](https://atillai.ir)؛
بنیان‌گذار: مهدی پورعبداله (کارشناسی ارشد آمار کاربردی).
