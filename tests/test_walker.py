from __future__ import annotations
from pathlib import Path

from mira.config import load_config
from mira.walker import iter_indexable_files


def test_walker_returns_only_md(tmp_root: Path):
    cfg = load_config(tmp_root)
    paths = sorted(p.relative_to(tmp_root) for p in iter_indexable_files(cfg))
    assert paths == [Path("drafts/skip-me.md"), Path("notes/alpha.md"), Path("notes/beta.md")]


def test_walker_skips_dotfiles(tmp_root: Path):
    """The unconfigurable baseline: any path with a '.foo' component is skipped."""
    (tmp_root / ".secret").mkdir()
    (tmp_root / ".secret" / "leaked.md").write_text("nope")
    cfg = load_config(tmp_root)
    rel = [p.relative_to(tmp_root) for p in iter_indexable_files(cfg)]
    assert all(".secret" not in str(p) for p in rel)


def test_walker_skips_dot_components_at_any_depth(tmp_root: Path):
    deep = tmp_root / "a" / ".cache" / "x"
    deep.mkdir(parents=True)
    (deep / "x.md").write_text("nope")
    cfg = load_config(tmp_root)
    rel = [str(p.relative_to(tmp_root)) for p in iter_indexable_files(cfg)]
    assert not any(".cache" in p for p in rel)


def test_walker_applies_exclude_paths(tmp_root: Path, monkeypatch):
    cfg = load_config(tmp_root)
    cfg.exclude_paths = ["drafts/**"]
    rel = sorted(str(p.relative_to(tmp_root)) for p in iter_indexable_files(cfg))
    assert rel == ["notes/alpha.md", "notes/beta.md"]


def test_walker_applies_extension_whitelist(tmp_root: Path):
    (tmp_root / "notes" / "ignored.txt").write_text("not md")
    cfg = load_config(tmp_root)
    rel = [p.suffix for p in iter_indexable_files(cfg)]
    assert all(s == ".md" for s in rel)


def test_walker_applies_max_size(tmp_root: Path):
    big = tmp_root / "notes" / "big.md"
    big.write_text("x" * 10_000)
    cfg = load_config(tmp_root)
    cfg.max_size_bytes = 5_000
    rel = [p.name for p in iter_indexable_files(cfg)]
    assert "big.md" not in rel
