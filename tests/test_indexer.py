from __future__ import annotations
from pathlib import Path

from mira.config import load_config
from mira.db import INDEXER_LOCK, documents, open_db
from mira.indexer import run_index


def _doc_count(cfg) -> int:
    db = open_db(cfg)
    try:
        return documents(db).count()
    finally:
        db.close()


def _doc_ids(cfg) -> list[str]:
    db = open_db(cfg)
    try:
        return [d.id for d in documents(db)]
    finally:
        db.close()


def test_paths_only_indexes_all_md_files(tmp_root: Path):
    cfg = load_config(tmp_root)
    stats = run_index(cfg, paths_only=True, full=False)
    assert stats.files_seen == 3
    assert stats.files_changed == 3
    assert _doc_count(cfg) == 3


def test_paths_only_is_idempotent(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    stats = run_index(cfg, paths_only=True, full=False)
    assert stats.files_seen == 3
    assert stats.files_changed == 0
    assert _doc_count(cfg) == 3


def test_garbage_collects_deleted_files(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    assert _doc_count(cfg) == 3
    (tmp_root / "drafts" / "skip-me.md").unlink()
    stats = run_index(cfg, paths_only=True, full=False)
    assert stats.files_deleted == 1
    assert _doc_count(cfg) == 2


def test_dotfile_not_indexed(tmp_root: Path):
    (tmp_root / ".dotted").mkdir()
    (tmp_root / ".dotted" / "secret.md").write_text("nope")
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    assert _doc_count(cfg) == 3
    assert all(".dotted" not in i for i in _doc_ids(cfg))


def test_lock_held_run_is_a_noop(tmp_root: Path):
    cfg = load_config(tmp_root)
    db = open_db(cfg)
    try:
        with db.lock(INDEXER_LOCK, timeout=10.0):
            stats = run_index(cfg, paths_only=True, full=False)
            assert stats.skipped is True
    finally:
        db.close()
