"""Frontmatter parser + content fingerprint helpers."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)


@dataclass
class ParsedFile:
    path: Path
    body: str
    frontmatter: dict
    kind: str | None
    tags: list[str]
    mtime: float
    size: int
    sha256: str


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _normalise_tags(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        return [raw]
    if isinstance(raw, (list, tuple)):
        return [str(x) for x in raw if x is not None]
    return []


def parse_file(path: Path) -> ParsedFile:
    """Read a file from disk and parse its frontmatter + body."""
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")

    m = _FRONTMATTER_RE.match(text)
    fm: dict = {}
    body = text
    if m:
        try:
            parsed = yaml.safe_load(m.group(1))
            if isinstance(parsed, dict):
                fm = parsed
                body = text[m.end():]
        except yaml.YAMLError:
            fm = {}
            body = text  # keep the whole file when frontmatter is malformed

    stat = path.stat()
    return ParsedFile(
        path=path,
        body=body,
        frontmatter=fm,
        kind=(fm.get("type") if isinstance(fm.get("type"), str) else None),
        tags=_normalise_tags(fm.get("tags")),
        mtime=stat.st_mtime,
        size=stat.st_size,
        sha256=sha256_bytes(raw),
    )
