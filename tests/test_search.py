from __future__ import annotations
from pathlib import Path

from mira.config import load_config
from mira.indexer import run_index
import pytest

from mira.search import Hit, search_fts


def test_fts_finds_known_phrase(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    hits = search_fts(cfg, "alpha topic", top_k=10)
    assert any("alpha.md" in h.path for h in hits)


def test_fts_returns_zero_when_no_match(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    assert search_fts(cfg, "nonexistent_zxqv_xyzzy", top_k=10) == []


def test_fts_respects_top_k(tmp_root: Path):
    notes_dir = tmp_root / "notes"
    for i in range(20):
        (notes_dir / f"n{i}.md").write_text("repeat token foo " * 50)
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    hits = search_fts(cfg, "foo", top_k=5)
    assert len(hits) <= 5


@pytest.mark.embed
def test_semantic_recalls_paraphrase(tmp_root: Path):
    pytest.importorskip("fastembed")
    (tmp_root / "notes" / "spanish.md").write_text(
        "---\ntype: note\n---\n\nLa inclusión bancaria en la isla mejoró notablemente.\n"
    )
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=False, full=False)
    from mira.search import search_semantic

    hits = search_semantic(cfg, "banking inclusion in the island", top_k=5)
    assert any("spanish.md" in h.path for h in hits)


def test_rrf_fuses_two_ranked_lists():
    from mira.search import Hit, rrf_merge

    a = [
        Hit(rank=1, score=0.9, path="x", kind=None, tags=[], mtime=0.0, snippet=""),
        Hit(rank=2, score=0.7, path="y", kind=None, tags=[], mtime=0.0, snippet=""),
    ]
    b = [
        Hit(rank=1, score=0.8, path="y", kind=None, tags=[], mtime=0.0, snippet=""),
        Hit(rank=2, score=0.6, path="z", kind=None, tags=[], mtime=0.0, snippet=""),
    ]
    fused = rrf_merge([a, b], top_k=3, k=60)
    paths = [h.path for h in fused]
    assert paths[0] == "y"  # appears in both lists → above singletons
    assert set(paths) == {"x", "y", "z"}


@pytest.mark.embed
def test_hybrid_returns_hits(tmp_root: Path):
    pytest.importorskip("fastembed")
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=False, full=False)
    from mira.search import search_hybrid

    hits = search_hybrid(cfg, "alpha", top_k=5)
    assert hits
    assert all(isinstance(h.rank, int) for h in hits)


def test_path_filter_keeps_only_matching(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    from mira.search import SearchFilters

    f = SearchFilters(paths=["notes/*"])
    hits = search_fts(cfg, "alpha", top_k=10, filters=f)
    assert all(h.path.startswith("notes/") for h in hits)


def test_kind_filter(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    from mira.search import SearchFilters

    hits = search_fts(cfg, "alpha", top_k=10, filters=SearchFilters(kind="note"))
    assert all(h.kind == "note" for h in hits)


def test_tag_filter_intersection(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    from mira.search import SearchFilters

    f = SearchFilters(tags=["alpha"], tag_mode="all")
    hits = search_fts(cfg, "alpha", top_k=10, filters=f)
    for h in hits:
        assert "alpha" in h.tags


def test_since_filter(tmp_root: Path):
    import time

    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    from mira.search import SearchFilters

    future = time.time() + 1_000_000
    hits = search_fts(cfg, "alpha", top_k=10, filters=SearchFilters(since=future))
    assert hits == []
