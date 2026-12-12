"""Synthetic demo dataset generator — clearly labelled, seeded, fake.

⚠️ **This data is synthetic.**  It is generated in code from a fixed
random seed purely so the demo, the tests and the README example have
something realistic-shaped to profile.  It does not describe any real
people, customers or company, and no statistic computed from it says
anything about the real world.

The shape mimics a typical Iranian customer/employee export: Persian
headers, a Jalali registration-date column (written with Persian
digits, as real exports often are), a categorical city column, a
boolean column, income correlated with work experience, a few missing
cells and a couple of planted outliers for the detectors to find.
"""

from __future__ import annotations

import csv
import io
import random

from .normalize import to_persian_digits

__all__ = ["SAMPLE_COLUMNS", "generate_sample_rows", "generate_sample_csv", "SAMPLE_CSV"]

SAMPLE_COLUMNS = [
    "شهر",
    "سن",
    "سابقه_کار_سال",
    "درآمد_ماهانه_تومان",
    "امتیاز_رضایت",
    "تاریخ_ثبت‌نام",
    "فعال",
]

_CITIES = ["تهران", "تبریز", "مشهد", "اصفهان", "شیراز"]
_CITY_WEIGHTS = [0.38, 0.22, 0.16, 0.14, 0.10]


def generate_sample_rows(rows: int = 60, *, seed: int = 42) -> list[dict[str, str]]:
    """Generate ``rows`` synthetic records (deterministic for a seed)."""
    rng = random.Random(seed)
    records: list[dict[str, str]] = []
    for i in range(rows):
        age = int(min(68, max(19, rng.gauss(36, 9))))
        experience = max(0, min(age - 18, int(rng.gauss(age - 26, 4))))
        # Income (toman/month) grows with experience, plus noise.
        income = int((9_000_000 + experience * 650_000) * rng.lognormvariate(0, 0.28))
        satisfaction = round(min(5.0, max(1.0, rng.gauss(3.7, 0.8))), 1)
        year = rng.choice([1401, 1402, 1402, 1403, 1403])
        month = rng.randint(1, 12)
        day = rng.randint(1, 28)
        record = {
            "شهر": rng.choices(_CITIES, weights=_CITY_WEIGHTS)[0],
            "سن": str(age),
            "سابقه_کار_سال": str(experience),
            "درآمد_ماهانه_تومان": str(income),
            "امتیاز_رضایت": str(satisfaction),
            # Persian digits on purpose: real exports look like this.
            "تاریخ_ثبت‌نام": to_persian_digits(f"{year}/{month:02d}/{day:02d}"),
            "فعال": "بله" if rng.random() < 0.82 else "خیر",
        }
        # Planted imperfections, so the demo has something to find:
        if i % 17 == 5:
            record["درآمد_ماهانه_تومان"] = ""  # missing income
        if i % 23 == 7:
            record["امتیاز_رضایت"] = "نامشخص"  # missing, Persian placeholder
        if i in (11, 47) and rows > 47:
            record["درآمد_ماهانه_تومان"] = str(income * 14)  # income outliers
        if i == 29 and rows > 29:
            record["سن"] = "121"  # age outlier (data-entry error shape)
        records.append(record)
    return records


def generate_sample_csv(rows: int = 60, *, seed: int = 42) -> str:
    """The synthetic dataset as CSV text (see module warning)."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=SAMPLE_COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(generate_sample_rows(rows, seed=seed))
    return buffer.getvalue()


#: The default 60-row synthetic demo dataset.
SAMPLE_CSV = generate_sample_csv()
