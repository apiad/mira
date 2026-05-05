from __future__ import annotations
from pathlib import Path

import pytest

pytest.importorskip("fastembed")

from mira.config import load_config
from mira.db import STATE, chunks, open_db, vectors
from mira.indexer import run_index


def test_full_index_populates_chunks_with_embeddings(tmp_root: Path):
    cfg = load_config(tmp_root)
    stats = run_index(cfg, paths_only=False, full=False)
    assert stats.chunks_embedded > 0

    db = open_db(cfg)
    try:
        assert chunks(db).count() == stats.chunks_embedded
        assert vectors(db).count() == stats.chunks_embedded
    finally:
        db.close()


def test_idempotent_full_index_skips_unchanged(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=False, full=False)
    stats = run_index(cfg, paths_only=False, full=False)
    assert stats.files_changed == 0
    assert stats.chunks_embedded == 0


def test_full_reindex_repopulates_chunks_and_vectors(tmp_root: Path):
    cfg = load_config(tmp_root)
    first = run_index(cfg, paths_only=False, full=False)
    assert first.chunks_embedded > 0

    second = run_index(cfg, paths_only=False, full=True)
    assert second.chunks_embedded > 0

    db = open_db(cfg)
    try:
        assert chunks(db).count() == second.chunks_embedded
        assert vectors(db).count() == second.chunks_embedded
    finally:
        db.close()


def test_model_mismatch_aborts(tmp_root: Path):
    cfg = load_config(tmp_root)
    db = open_db(cfg)
    try:
        state = db.dict(STATE)
        state["embedding_model"] = "intfloat/multilingual-e5-small"
    finally:
        db.close()
    cfg.model = "some-other-model"
    with pytest.raises(SystemExit):
        run_index(cfg, paths_only=False, full=False)
