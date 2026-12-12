"""CLI subcommands and the Persian RTL web UI round-trip."""

import http.client
import io
import json
import threading

from data_science_toolkit_fa.cli import main
from data_science_toolkit_fa.web import make_server, render_page


def test_cli_demo_markdown(capsys):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "گزارش تحلیل اکتشافی داده" in out
    assert "تعداد ردیف: **60**" in out


def test_cli_demo_json(capsys):
    assert main(["demo", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["profile"]["row_count"] == 60


def test_cli_profile_file_and_output(tmp_path, capsys):
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("سن,شهر\n۳۰,تهران\n40,تبریز\n", encoding="utf-8")
    out_file = tmp_path / "report.md"
    assert main(["profile", str(csv_file), "-o", str(out_file)]) == 0
    report = out_file.read_text(encoding="utf-8")
    assert "سن" in report and "عدد صحیح" in report


def test_cli_profile_stdin(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("x\n1\n2\n3\n"))
    assert main(["profile", "-", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["profile"]["columns"][0]["mean"] == 2.0


def test_cli_profile_missing_file_returns_2(capsys):
    assert main(["profile", "/nonexistent/data.csv"]) == 2
    assert "error" in capsys.readouterr().err


def test_cli_sample_writes_csv(capsys):
    assert main(["sample", "--rows", "5"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[0].startswith("شهر,سن")
    assert len(lines) == 6  # header + 5 rows


def test_cli_convert_date_both_directions(capsys):
    assert main(["convert-date", "1403-01-01"]) == 0
    assert "2024-03-20" in capsys.readouterr().out
    assert main(["convert-date", "2024-03-20", "--from", "gregorian"]) == 0
    assert "1403-01-01" in capsys.readouterr().out
    assert main(["convert-date", "۱۴۰۳/۰۱/۰۱"]) == 0
    assert "2024-03-20" in capsys.readouterr().out


def test_cli_convert_date_invalid_returns_2(capsys):
    assert main(["convert-date", "1402-12-30"]) == 2
    assert "error" in capsys.readouterr().err


def test_render_page_shows_form_and_report():
    page = render_page()
    assert 'dir="rtl"' in page
    assert "تحلیل کن" in page
    assert "پروفایل ستون‌ها" in page  # demo data analysed by default
    assert "مصنوعی" in page  # synthetic-data label is visible


def test_web_server_round_trip():
    server = make_server("127.0.0.1", 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        conn.request("GET", "/")
        response = conn.getresponse()
        assert response.status == 200
        assert "جعبه‌ابزار" in response.read().decode("utf-8")

        from urllib.parse import urlencode

        body = urlencode({"csv": "x,y\n1,2\n3,4\n5,6\n7,9\n"})
        conn.request(
            "POST", "/", body=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response = conn.getresponse()
        assert response.status == 200
        assert "ماتریس همبستگی پیرسون" in response.read().decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()
