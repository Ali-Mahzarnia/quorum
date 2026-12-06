"""Turns the Markdown report into one HTML file with inline CSS, no script, no outside fonts.

It handles only what the templates write: headings, paragraphs, bullets, tables and code
spans. Text is escaped, so nothing in a claim can become markup.
"""

import re
from html import escape

CSS = (
    "body{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;"
    "color:#222}table{border-collapse:collapse;margin:1rem 0}"
    "td,th{border:1px solid #bbb;padding:.25rem .5rem;text-align:left;vertical-align:top}"
    "th{background:#eee}code{background:#f2f2f2;padding:0 .2rem}"
    "ul{padding-left:1.5rem}h2{margin-top:2rem}"
)
CODE = re.compile(r"`([^`]+)`")


def inline(text: str) -> str:
    return CODE.sub(lambda m: f"<code>{m.group(1)}</code>", escape(text, quote=False))


def row(line: str, tag: str) -> str:
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return "<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells) + "</tr>"


def is_divider(line: str) -> bool:
    return bool(re.fullmatch(r"\|(\s*-+\s*\|)+", line.strip()))


def table(lines: list[str]) -> str:
    body = [row(line, "td") for line in lines[2:]]
    return "<table>" + row(lines[0], "th") + "".join(body) + "</table>"


def render_html(markdown: str, title: str) -> str:
    out: list[str] = []
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        heading = re.match(r"(#{1,4}) (.*)", line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline(heading.group(2))}</h{level}>")
        elif line.startswith("|") and i + 1 < len(lines) and is_divider(lines[i + 1]):
            end = i + 2
            while end < len(lines) and lines[end].startswith("|"):
                end += 1
            out.append(table(lines[i:end]))
            i = end - 1
        elif re.match(r"\s*- ", line):
            indent = len(line) - len(line.lstrip())
            out.append(
                f'<ul style="margin-left:{indent}px"><li>{inline(line.strip()[2:])}</li></ul>'
            )
        elif line.strip():
            out.append(f"<p>{inline(line.strip())}</p>")
        i += 1
    page = "\n".join(out)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        f"<title>{escape(title)}</title><style>{CSS}</style></head><body>\n{page}\n</body></html>\n"
    )
