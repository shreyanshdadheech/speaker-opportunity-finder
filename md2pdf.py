#!/usr/bin/env python3
"""Markdown to a print-ready PDF, via styled HTML and headless Chrome.

Usage: md2pdf.py <input.md> <output.pdf> "<Doc title>"
"""
import html as htmllib
import pathlib
import subprocess
import sys

import markdown

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm; }
* { box-sizing: border-box; }
body {
  font-family: -apple-system, "Helvetica Neue", Helvetica, Arial, sans-serif;
  font-size: 10.4pt; line-height: 1.52; color: #1a1a1a; margin: 0;
  -webkit-font-smoothing: antialiased;
}
h1 {
  font-size: 20pt; line-height: 1.22; margin: 0 0 4pt; color: #000;
  border-bottom: 2.5pt solid #b8860b; padding-bottom: 7pt; letter-spacing: -0.2pt;
}
h2 {
  font-size: 14pt; margin: 22pt 0 7pt; color: #000; padding-bottom: 3pt;
  border-bottom: 0.8pt solid #d8d8d8; page-break-after: avoid; letter-spacing: -0.1pt;
}
h3 { font-size: 11.6pt; margin: 15pt 0 5pt; color: #1a1a1a; page-break-after: avoid; }
h4 { font-size: 10.6pt; margin: 12pt 0 4pt; color: #333; page-break-after: avoid; }
p { margin: 0 0 7pt; }
ul, ol { margin: 0 0 8pt; padding-left: 17pt; }
li { margin-bottom: 3.5pt; }
li > ul, li > ol { margin-top: 3.5pt; }
strong { color: #000; font-weight: 650; }
a { color: #0b5ca8; text-decoration: none; word-break: break-word; }

table {
  border-collapse: collapse; width: 100%; margin: 9pt 0 13pt;
  font-size: 8.7pt; page-break-inside: avoid;
}
th {
  background: #f2efe6; border: 0.6pt solid #c9c2ad; padding: 5pt 6pt;
  text-align: left; font-weight: 650; color: #000; vertical-align: bottom;
}
td { border: 0.6pt solid #d9d9d9; padding: 5pt 6pt; vertical-align: top; }
tr:nth-child(even) td { background: #fbfaf7; }

blockquote {
  margin: 11pt 0; padding: 9pt 13pt; background: #fdf8ec;
  border-left: 3.5pt solid #b8860b; page-break-inside: avoid;
}
blockquote p { margin: 0 0 5pt; }
blockquote p:last-child { margin-bottom: 0; }

code {
  font-family: "SF Mono", Menlo, Consolas, monospace; font-size: 8.9pt;
  background: #f4f4f2; padding: 1pt 3.5pt; border-radius: 2.5pt;
}
pre { background: #f6f6f4; padding: 8pt; border-radius: 3pt; overflow-x: auto; font-size: 8.6pt; }
pre code { background: none; padding: 0; }

hr { border: none; border-top: 0.8pt solid #ddd; margin: 18pt 0; }

.cover-meta {
  color: #666; font-size: 9pt; margin: 0 0 16pt; padding-bottom: 10pt;
  border-bottom: 0.6pt solid #e8e8e8;
}
h2, h3, table, blockquote { break-inside: avoid; }
"""

HEAD = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>{title}</title>
<style>{css}</style></head><body>
<div class="cover-meta">{meta}</div>
{body}
</body></html>"""


def main():
    src, out, title = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
    text = src.read_text(encoding="utf-8")

    body = markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "toc", "sane_lists", "attr_list"],
        output_format="html5",
    )
    meta = (
        f"<strong>{htmllib.escape(title)}</strong> &nbsp;·&nbsp; "
        f"Prepared for Genetrix &nbsp;·&nbsp; 16 October 2026 "
        f"&nbsp;·&nbsp; source: <code>{htmllib.escape(src.name)}</code>"
    )
    page = HEAD.format(title=htmllib.escape(title), css=CSS, meta=meta, body=body)

    tmp_html = pathlib.Path("/tmp") / (out.stem + ".html")
    tmp_html.write_text(page, encoding="utf-8")

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()

    subprocess.run(
        [
            CHROME, "--headless", "--disable-gpu", "--no-sandbox",
            "--no-pdf-header-footer", "--virtual-time-budget=12000",
            f"--print-to-pdf={out}", tmp_html.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=180,
    )

    if not out.exists() or out.stat().st_size < 4000:
        raise SystemExit(f"FAILED: {out} missing or too small")
    print(f"OK  {out}  {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
