"""Split the Markdown policies into section-level chunks.

Each chunk gets an id like "remote-access-policy.md#3" or "password-policy.md#2.1",
which is what the model cites and what the eval dataset expects in `source`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

HEADING = re.compile(r"^(#{2,3})\s+(.*)$")
SECTION_NO = re.compile(r"^(\d+(?:\.\d+)*)\.?\s")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)


@dataclass
class Chunk:
    id: str            # "file.md#2.1"
    doc: str           # "file.md"
    section: str       # "2.1"
    title: str         # document title
    heading: str       # section heading
    meta: str          # compact header info (ID, version, effective date, status ...)
    text: str          # section body
    extra: dict = field(default_factory=dict)

    def render(self) -> str:
        return f"{self.title} | {self.meta}\n{self.heading}\n{self.text}".strip()


def _parse_meta(header: str) -> str:
    """Turn the '| Field | Value |' table under the title into one line."""
    parts = []
    for line in header.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] not in ("Field", "---", "") and not set(cells[0]) <= {"-"}:
            parts.append(f"{cells[0]}: {cells[1]}")
    return " | ".join(parts)


def chunk_document(path: Path, strip_html_comments: bool = False) -> list[Chunk]:
    raw = path.read_text(encoding="utf-8")
    if strip_html_comments:
        raw = HTML_COMMENT.sub("", raw)
    lines = raw.splitlines()

    title = next((l[2:].strip() for l in lines if l.startswith("# ")), path.stem)
    first_heading = next((i for i, l in enumerate(lines) if HEADING.match(l)), len(lines))
    meta = _parse_meta("\n".join(lines[:first_heading]))

    chunks: list[Chunk] = []
    # Header (title, metadata, disclaimer) as its own chunk "#0" — carries
    # effective dates and "Supersedes" lines that matter for conflicts.
    header_body = "\n".join(l for l in lines[1:first_heading] if l.strip())
    chunks.append(Chunk(f"{path.name}#0", path.name, "0", title, "Document header", meta, header_body))

    current_h2: tuple[str, str] | None = None
    buf: list[str] = []
    cur_id, cur_heading = None, None

    def flush():
        if cur_id and "\n".join(buf).strip():
            chunks.append(Chunk(f"{path.name}#{cur_id}", path.name, cur_id, title, cur_heading, meta,
                                "\n".join(buf).strip()))

    for line in lines[first_heading:]:
        m = HEADING.match(line)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            num = SECTION_NO.match(text)
            sec = num.group(1) if num else re.sub(r"\W+", "-", text.lower()).strip("-")
            flush()
            buf = []
            if level == 2:
                current_h2 = (sec, text)
                cur_id, cur_heading = sec, text
            else:  # level 3: keep the parent heading for context
                parent = current_h2[1] if current_h2 else ""
                cur_id, cur_heading = sec, f"{parent} > {text}" if parent else text
            continue
        buf.append(line)
    flush()
    return chunks


def load_corpus(folder: Path, strip_html_comments: bool = False) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(folder.glob("*.md")):
        chunks.extend(chunk_document(path, strip_html_comments))
    return chunks
