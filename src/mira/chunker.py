"""Paragraph-greedy chunker.

Strategy:
  - Split the body on blank lines into paragraphs (lists / fenced code-blocks
    count as a single paragraph: we never split inside one).
  - Greedily concatenate paragraphs until the running estimated token count
    crosses target_tokens; then start a new chunk.
  - Headings (#, ##, ...) ride along with the FOLLOWING paragraph so the chunk
    has context.
  - Token count is approximated as `len(text) // 4` (cheap, model-agnostic; we
    never claim exactness, only "within ~25% of an embedder's tokeniser").

Returns a list of Chunk dataclasses with .index and .text.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_BLANK_LINE = re.compile(r"\n\s*\n")
_FENCE = re.compile(r"^```", re.MULTILINE)
_HEADING = re.compile(r"^#{1,6}\s+\S")


@dataclass
class Chunk:
    index: int
    text: str


def _approx_tokens(s: str) -> int:
    return max(1, len(s) // 4)


def _split_paragraphs(text: str) -> list[str]:
    """Split on blank lines, but keep fenced code blocks together."""
    if not text.strip():
        return []
    out: list[str] = []
    buf: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            buf.append(line)
            continue
        if in_fence:
            buf.append(line)
            continue
        if line.strip() == "":
            if buf:
                out.append("\n".join(buf).strip("\n"))
                buf = []
        else:
            buf.append(line)
    if buf:
        out.append("\n".join(buf).strip("\n"))
    return [p for p in out if p.strip()]


def _is_heading_only(p: str) -> bool:
    lines = [l for l in p.splitlines() if l.strip()]
    return len(lines) == 1 and bool(_HEADING.match(lines[0]))


def chunk_text(text: str, *, target_tokens: int) -> list[Chunk]:
    paragraphs = _split_paragraphs(text)
    chunks: list[Chunk] = []
    pending: list[str] = []
    pending_tokens = 0
    pending_heading: str | None = None

    def flush():
        nonlocal pending, pending_tokens, pending_heading
        if pending:
            body = "\n\n".join(pending).strip()
            if body:
                chunks.append(Chunk(index=len(chunks), text=body))
        pending = []
        pending_tokens = 0
        pending_heading = None

    for para in paragraphs:
        if _is_heading_only(para):
            # Hold the heading; attach it to the next non-heading paragraph.
            if pending:
                # Headings start a new chunk if anything is buffered.
                flush()
            pending_heading = para
            continue

        para_with_heading = (pending_heading + "\n\n" + para) if pending_heading else para
        pending_heading = None
        ptoks = _approx_tokens(para_with_heading)

        if pending and pending_tokens + ptoks > target_tokens:
            flush()
        pending.append(para_with_heading)
        pending_tokens += ptoks

    flush()
    return chunks
