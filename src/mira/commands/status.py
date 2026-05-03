import microcli as m

from mira import app

from mira.config import discover_and_load
from mira.db import STATE, chunks, documents, open_db


def _state_get(state, key: str, default=None):
    try:
        return state.get(key)
    except KeyError:
        return default


@app.command
def status() -> None:
    """Print last-run stats, doc/chunk counts, model, db path, root."""
    try:
        cfg = discover_and_load()
    except FileNotFoundError as e:
        m.fail(str(e))
        return
    db = open_db(cfg)
    try:
        state = db.dict(STATE)
        m.ok(f"root: {cfg.root}")
        m.info(f"db: {cfg.db_path}")
        size_mb = (
            cfg.db_path.stat().st_size / 1024 / 1024 if cfg.db_path.is_file() else 0.0
        )
        m.info(f"db_size_mb: {size_mb:.2f}")
        m.info(f"documents: {documents(db).count()}")
        m.info(f"chunks: {chunks(db).count()}")
        m.info(f"model: {_state_get(state, 'embedding_model') or '(none yet)'}")
        m.info(f"embedding_dim: {_state_get(state, 'embedding_dim') or '—'}")
        m.info(f"last_run_at: {_state_get(state, 'last_run_at') or '—'}")
        m.info(f"last_run_files_seen: {_state_get(state, 'last_run_files_seen') or 0}")
        m.info(
            f"last_run_files_changed: {_state_get(state, 'last_run_files_changed') or 0}"
        )
    finally:
        db.close()
