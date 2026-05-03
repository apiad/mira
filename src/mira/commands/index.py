from typing import Annotated
import microcli as m

from mira import app

from mira.config import discover_and_load
from mira.indexer import run_index


@app.command
def index(
    full: Annotated[bool, "Re-embed everything; ignore fingerprints"] = False,
    paths_only: Annotated[bool, "FTS only; skip embedding step"] = False,
) -> None:
    """Build or refresh the index. Incremental by default; idempotent."""
    try:
        cfg = discover_and_load()
    except FileNotFoundError as e:
        m.fail(str(e))
        return
    stats = run_index(cfg, paths_only=paths_only, full=full)
    if stats.skipped:
        m.info("skipped: another mira index is running")
        return
    m.ok(
        f"seen={stats.files_seen} changed={stats.files_changed} "
        f"deleted={stats.files_deleted} chunks_embedded={stats.chunks_embedded}"
    )
