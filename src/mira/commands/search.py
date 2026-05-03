import sys
from datetime import datetime, timezone
from typing import Annotated

import microcli as m

from mira import app

from mira.config import discover_and_load
from mira.output import render_human, render_json, render_paths
from mira.search import (
    SearchFilters,
    search_fts,
    search_hybrid,
    search_semantic,
)


def _parse_date(s: str) -> float | None:
    if not s:
        return None
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()


@app.command
def search(
    query: Annotated[str, "Search query (FTS by default; use --semantic for vector)"],
    fts: Annotated[bool, "FTS-only (no embeddings)"] = False,
    semantic: Annotated[bool, "Semantic-only (no FTS)"] = False,
    json: Annotated[bool, "JSON output for agents"] = False,
    paths: Annotated[bool, "Paths only, one per line"] = False,
    top_k: Annotated[int, "Max results (default 10)"] = 10,
    path_glob: Annotated[str, "--path glob (separate multiples with ';')"] = "",
    kind: Annotated[str, "Frontmatter type filter"] = "",
    tag: Annotated[str, "Tag filter (separate multiples with ';')"] = "",
    tag_mode: Annotated[str, "'any' or 'all'"] = "any",
    since: Annotated[str, "ISO date — mtime >= since"] = "",
    until: Annotated[str, "ISO date — mtime <= until"] = "",
) -> None:
    """Search the indexed root."""
    if fts and semantic:
        m.fail("--fts and --semantic are mutually exclusive")
        return
    try:
        cfg = discover_and_load()
    except FileNotFoundError as e:
        m.fail(str(e))
        return
    filters = SearchFilters(
        paths=[p for p in path_glob.split(";") if p],
        kind=kind or None,
        tags=[t for t in tag.split(";") if t],
        tag_mode=tag_mode if tag_mode in ("any", "all") else "any",
        since=_parse_date(since),
        until=_parse_date(until),
    )
    if fts:
        hits = search_fts(cfg, query, top_k=top_k, filters=filters)
    elif semantic:
        hits = search_semantic(cfg, query, top_k=top_k, filters=filters)
    else:
        hits = search_hybrid(cfg, query, top_k=top_k, filters=filters)

    if json:
        sys.stdout.write(render_json(hits) + "\n")
    elif paths:
        sys.stdout.write(render_paths(hits) + "\n")
    else:
        sys.stdout.write(render_human(hits) + "\n")
