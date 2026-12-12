"""Minimal Persian RTL web UI on the stdlib ``http.server``.

Paste CSV text (or start from the synthetic demo data), get the column
profile, outlier counts and correlation matrices.  White/orange,
right-to-left, no JavaScript framework and no external assets — the
whole page is rendered server-side.
"""

from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .analysis import analyze_dataset
from .profile import load_csv_text
from .report import _HTML_CSS, report_body_html
from .sample import SAMPLE_CSV

__all__ = ["render_page", "make_server", "serve"]

_EXTRA_CSS = """
textarea{width:100%;min-height:220px;padding:12px;border:1px solid #fdba74;
border-radius:10px;font-family:inherit;font-size:14px;line-height:1.8;
direction:ltr;text-align:left}
button{background:#f97316;color:#fff;border:0;border-radius:10px;
padding:10px 28px;font-size:16px;cursor:pointer;font-family:inherit}
button:hover{background:#ea580c}
.note{color:#888;font-size:13px}
"""


def render_page(csv_text: str = SAMPLE_CSV, *, analyse: bool = True) -> str:
    """Render the full page; with ``analyse`` the report is included."""
    report = ""
    if analyse and csv_text.strip():
        fieldnames, rows = load_csv_text(csv_text)
        if fieldnames:
            report = report_body_html(analyze_dataset(fieldnames, rows))
        else:
            report = '<div class="card">داده‌ای برای تحلیل پیدا نشد.</div>'
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fa" dir="rtl">\n<head>\n<meta charset="utf-8">\n'
        "<title>جعبه‌ابزار تحلیل اکتشافی داده — AtillAI</title>\n"
        f"<style>{_HTML_CSS}{_EXTRA_CSS}</style>\n</head>\n<body>\n"
        "<header><h1>جعبه‌ابزار تحلیل اکتشافی داده</h1>"
        "<p>پروفایل ستون‌ها، مقادیر گمشده و پرت، همبستگی و تاریخ جلالی — "
        'نمونهٔ متن‌باز <a href="https://atillai.ir">AtillAI</a></p></header>\n'
        "<main>\n"
        '<div class="card"><h2>دادهٔ CSV</h2>'
        '<form method="post" action="/">'
        f'<textarea name="csv" spellcheck="false">{html.escape(csv_text)}</textarea>'
        '<p class="note">دادهٔ پیش‌فرض، دادهٔ مصنوعی نمایشی است '
        "(synthetic) و به هیچ شخص یا شرکت واقعی مربوط نیست. "
        "CSV خودتان را جایگزین کنید؛ ارقام فارسی و تاریخ جلالی پشتیبانی می‌شود.</p>"
        '<button type="submit">تحلیل کن</button></form></div>\n'
        f"{report}\n</main>\n"
        "<footer>نسخهٔ تولیدی تحلیل داده و هوش مصنوعی در "
        '<a href="https://atillai.ir">atillai.ir</a></footer>\n'
        "</body>\n</html>"
    )


class _Handler(BaseHTTPRequestHandler):
    def _send(self, page: str) -> None:
        body = page.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        self._send(render_page())

    def do_POST(self) -> None:  # noqa: N802 (http.server API)
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        csv_text = parse_qs(raw).get("csv", [""])[0]
        self._send(render_page(csv_text))

    def log_message(self, format: str, *args: object) -> None:
        pass  # keep the console quiet


def make_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    """Create (but do not start) the web UI server — handy for tests."""
    return ThreadingHTTPServer((host, port), _Handler)


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Run the web UI until interrupted (Ctrl+C)."""
    server = make_server(host, port)
    print(f"AtillAI EDA web UI: http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
