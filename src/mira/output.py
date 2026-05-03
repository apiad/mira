"""Render Hit lists as human text, JSON, or paths-only."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from mira.search import Hit


def _fmt_mtime(ts: float) -> str:
    if not ts:
        return "—"
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def render_human(hits: list[Hit]) -> str:
    if not hits:
        return "no hits"
    lines: list[str] = []
    for h in hits:
        lines.append(f"#{h.rank}  {h.path}  [score {h.score:.2f}]")
        snippet = h.snippet.replace("\n", " ")
        if len(snippet) > 240:
            snippet = snippet[:240].rsplit(" ", 1)[0] + "…"
        lines.append(f"    {snippet}")
        meta = []
        if h.kind:
            meta.append(f"kind: {h.kind}")
        if h.tags:
            meta.append(f"tags: {', '.join(h.tags)}")
        meta.append(f"mtime: {_fmt_mtime(h.mtime)}")
        lines.append(f"    {' | '.join(meta)}")
        lines.append("")
    return "\n".join(lines).rstrip()


def render_paths(hits: list[Hit]) -> str:
    return "\n".join(h.path for h in hits)


def render_json(hits: list[Hit]) -> str:
    return json.dumps(
        [
            {
                "rank": h.rank,
                "score": h.score,
                "path": h.path,
                "kind": h.kind,
                "tags": h.tags,
                "mtime": h.mtime,
                "snippet": h.snippet,
                "chunk_id": h.chunk_id,
            }
            for h in hits
        ],
        indent=2,
        ensure_ascii=False,
    )
