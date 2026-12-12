"""Command-line interface: ``atillai-eda profile|demo|sample|convert-date|serve``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analysis import analyze_dataset
from .jalali import (
    format_jalali_date,
    gregorian_to_jalali,
    jalali_to_gregorian,
    parse_jalali_date,
)
from .normalize import normalize_digits
from .profile import load_csv_text
from .report import to_html, to_json, to_markdown
from .sample import SAMPLE_CSV, generate_sample_csv

__all__ = ["main", "build_parser"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atillai-eda",
        description="Exploratory data analysis for CSV data with Persian "
                    "digits and Jalali dates. By AtillAI, atillai.ir.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    profile_cmd = sub.add_parser("profile", help="profile a CSV file (or stdin with '-')")
    profile_cmd.add_argument("file", help="path to a .csv file, or '-' for stdin")
    profile_cmd.add_argument("--format", choices=["md", "html", "json"], default="md")
    profile_cmd.add_argument("-o", "--output", help="write to this file instead of stdout")

    demo_cmd = sub.add_parser(
        "demo", help="profile the built-in synthetic demo dataset"
    )
    demo_cmd.add_argument("--format", choices=["md", "html", "json"], default="md")
    demo_cmd.add_argument("-o", "--output", help="write to this file instead of stdout")

    sample_cmd = sub.add_parser(
        "sample", help="write the synthetic demo CSV (labelled synthetic data)"
    )
    sample_cmd.add_argument("--rows", type=int, default=60)
    sample_cmd.add_argument("--seed", type=int, default=42)
    sample_cmd.add_argument("-o", "--output", help="write to this file instead of stdout")

    convert_cmd = sub.add_parser(
        "convert-date", help="convert a date between Jalali and Gregorian"
    )
    convert_cmd.add_argument("date", help="YYYY-MM-DD (either calendar)")
    convert_cmd.add_argument(
        "--from",
        dest="from_calendar",
        choices=["jalali", "gregorian"],
        default="jalali",
        help="calendar of the input date (default: jalali)",
    )

    serve_cmd = sub.add_parser("serve", help="run the Persian RTL web UI")
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8000)
    return parser


def _emit(rendered: str, output: str | None) -> None:
    if output:
        Path(output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)


def _render(csv_text: str, fmt: str) -> str:
    fieldnames, rows = load_csv_text(csv_text)
    if not fieldnames:
        raise ValueError("no CSV header found in input")
    result = analyze_dataset(fieldnames, rows)
    if fmt == "json":
        return to_json(result)
    if fmt == "html":
        return to_html(result)
    return to_markdown(result)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "serve":
        from .web import serve

        serve(args.host, args.port)
        return 0

    if args.command == "sample":
        _emit(generate_sample_csv(args.rows, seed=args.seed).rstrip("\n"), args.output)
        return 0

    if args.command == "convert-date":
        text = normalize_digits(args.date.strip())
        try:
            if args.from_calendar == "jalali":
                parsed = parse_jalali_date(text)
                if parsed is None:
                    raise ValueError(f"not a valid Jalali date: {args.date}")
                gy, gm, gd = jalali_to_gregorian(*parsed)
                print(f"{format_jalali_date(parsed)} (جلالی) = {gy:04d}-{gm:02d}-{gd:02d} (میلادی)")
            else:
                parts = text.replace("/", "-").split("-")
                gy, gm, gd = (int(part) for part in parts)
                jalali = gregorian_to_jalali(gy, gm, gd)
                print(f"{gy:04d}-{gm:02d}-{gd:02d} (میلادی) = {format_jalali_date(jalali)} (جلالی)")
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0

    if args.command == "demo":
        _emit(_render(SAMPLE_CSV, args.format), args.output)
        return 0

    # profile
    if args.file == "-":
        csv_text = sys.stdin.read()
    else:
        try:
            csv_text = Path(args.file).read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"error: cannot read {args.file}: {exc.strerror}", file=sys.stderr)
            return 2
    try:
        rendered = _render(csv_text, args.format)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    _emit(rendered, args.output)
    return 0
