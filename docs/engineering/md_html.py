#!/usr/bin/env python3
"""Render the YuHou-01 engineering reports (docs/engineering/yuhou01_*.md) and the lessons (docs/learn/[0-9]*.md)
as standalone HTML pages.

The Markdown stays the source (gen_docs.py and reviews edit it); each .html next to it is generated, with images
embedded so a page opens on its own, on a phone or offline. Links between reports point at the .html pages.

    python docs/engineering/md_html.py           # write the .html pages
    python docs/engineering/md_html.py --check   # exit 1 if any page is out of date (CI)
"""
import base64
import html
import re
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
SOURCES = sorted(HERE.glob("yuhou01_*.md"))
LESSONS = sorted((HERE.parent / "learn").glob("[0-9]*.md"))
MIME = {"svg": "svg+xml"}
STATUS = {"PASS": "pass", "PARTIAL": "partial", "OPEN": "open", "BLOCKED": "blocked", "FAIL": "blocked"}
CSS = """
:root{--navy:#1C2B44;--orange:#F08C2E;--line:#d6dce6;--soft:#F3F5F8}
*{box-sizing:border-box}
body{font-family:Inter,"Segoe UI",Roboto,sans-serif;max-width:980px;margin:0 auto;padding:16px 18px 60px;
color:var(--navy);line-height:1.55;font-size:16px}
h1{font-size:26px;border-bottom:3px solid var(--orange);padding-bottom:8px;margin-top:8px}
h2{font-size:21px;margin-top:36px;border-bottom:1px solid var(--line);padding-bottom:4px}
h3{font-size:17px;margin-top:26px;background:var(--soft);padding:6px 10px;border-left:4px solid var(--orange)}
a{color:#2459a8}
.tbl{overflow-x:auto;margin:12px 0}
table{border-collapse:collapse;font-size:14px;min-width:100%}
th,td{border:1px solid var(--line);padding:6px 8px;vertical-align:top;text-align:left}
th{background:var(--navy);color:#fff;font-weight:600}
tr:nth-child(even) td{background:#fafbfc}
code{background:var(--soft);padding:1px 4px;border-radius:3px;font-size:90%}
pre{background:var(--soft);padding:10px;overflow-x:auto;border-radius:4px}
pre code{background:none;padding:0}
blockquote{margin:12px 0;padding:8px 14px;border-left:4px solid var(--orange);background:#fff7ef}
img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:4px}
.st{display:inline-block;padding:0 7px;border-radius:10px;font-size:12px;font-weight:700;letter-spacing:.3px;color:#fff}
.st.pass{background:#2e8b57}.st.partial{background:#d08a00}.st.open{background:#5b6b82}.st.blocked{background:#c0392b}
nav{font-size:14px;margin-bottom:6px}
footer{margin-top:40px;font-size:12px;color:#6b778a}
"""


def data_uri(src, base):
    """A local image as a data: URI, so the page opens on its own; anything else unchanged."""
    path = (base / src).resolve()
    if src.startswith(("http", "data:")) or not path.exists():
        return src
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:image/{MIME.get(path.suffix[1:], path.suffix[1:])};base64,{data}"


def embed(match, base):
    return f"![{match.group(1)}]({data_uri(match.group(2), base)})"


def badges(body):
    """Colour the status words inside table cells, outside code and links."""
    def cell(m):
        text = re.sub(r"\b(PASS|PARTIAL|OPEN|BLOCKED|FAIL)\b",
                      lambda s: f'<span class="st {STATUS[s.group(1)]}">{s.group(1)}</span>', m.group(2))
        return m.group(1) + text + m.group(3)
    return re.sub(r"(<td>)(.*?)(</td>)", cell, body)


def render(md_path):
    text = md_path.read_text()
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: embed(m, md_path.parent), text)
    text = re.sub(r'<img src="([^"]+)"', lambda m: f'<img src="{data_uri(m.group(1), md_path.parent)}"', text)
    text = re.sub(r"\((yuhou01_[a-z0-9_]+)\.md\)", r"(\1.html)", text)                  # links between reports
    text = re.sub(r"`(yuhou01_[a-z0-9_]+)\.md`", r"[`\1.md`](\1.html)", text)
    text = re.sub(r"\]\(([0-9][a-z0-9_]+)\.md\)", r"](\1.html)", text)                 # links between lessons
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    body = badges(body).replace("<table>", '<div class="tbl"><table>').replace("</table>", "</table></div>")
    title = re.search(r"^#\s+(.+)$", text, re.M)
    title = html.escape(title.group(1) if title else md_path.stem)
    group, label, lang = (LESSONS, "Lessons", "vi") if md_path in LESSONS else (SOURCES, "YuHou-01 reports", "en")
    others = " · ".join(f'<a href="{p.stem}.html">{p.stem.replace("yuhou01_", "")}</a>' for p in group)
    return (f"<!DOCTYPE html>\n<html lang='{lang}'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width, initial-scale=1'><title>{title}</title>"
            f"<style>{CSS}</style></head><body>\n<nav>{label}: {others}</nav>\n{body}\n"
            f"<footer>Generated from {md_path.name} by md_html.py: edit the Markdown, not this page.</footer>"
            f"\n</body></html>\n")


def main():
    check = "--check" in sys.argv
    stale = []
    for md in SOURCES + LESSONS:
        out, page = md.with_suffix(".html"), render(md)
        if check:
            if not out.exists() or out.read_text() != page:
                stale.append(out.name)
        else:
            out.write_text(page)
    if stale:
        print("out of date:", ", ".join(stale), "(run python docs/engineering/md_html.py)")
        sys.exit(1)
    print("up to date" if check else f"wrote {len(SOURCES) + len(LESSONS)} pages")


if __name__ == "__main__":
    main()
