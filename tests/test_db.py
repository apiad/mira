from __future__ import annotations
from pathlib import Path

from mira.config import load_config
from mira.db import open_db, INDEXER_LOCK, SCHEMA_VERSION


def test_open_db_creates_file(tmp_root: Path):
    cfg = load_config(tmp_root)
    db = open_db(cfg)
    assert cfg.db_path.is_file()
    db.close()


def test_state_dict_seeds_schema_version(tmp_root: Path):
    cfg = load_config(tmp_root)
    db = open_db(cfg)
    state = db.dict("state")
    assert state["schema_version"] == SCHEMA_VERSION
    assert state["root"] == str(cfg.root)
    db.close()


def test_lock_name_is_stable():
    assert INDEXER_LOCK == "mira-indexer"
