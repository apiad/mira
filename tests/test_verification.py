"""Implements the verification plan from the spec (§7).

Tests marked `@pytest.mark.slow` are skipped by default; run with `-m slow`.
Tests marked `@pytest.mark.embed` require fastembed and run real model loads.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from mira.config import load_config
from mira.indexer import run_index


def _run(*args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "mira.cli", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_v1_skeleton_help_lists_commands():
    r = subprocess.run(
        [sys.executable, "-m", "mira.cli", "--help"],
        capture_output=True,
        text=True,
    )
    for cmd in ("init", "index", "search", "status", "reset", "config"):
        assert cmd in r.stdout


def test_v2_root_discovery_from_subdir(tmp_path):
    (tmp_path / ".mira.yaml").write_text("model: m\n")
    sub = tmp_path / "a" / "b"
    sub.mkdir(parents=True)
    r = _run("status", cwd=sub)
    assert r.returncode == 0, r.stderr
    assert str(tmp_path) in r.stdout


def test_v3_walk_and_doc_count(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    expected = sum(
        1
        for p in tmp_root.rglob("*.md")
        if not any(part.startswith(".") for part in p.relative_to(tmp_root).parts)
    )
    r = _run("status", cwd=tmp_root)
    assert f"documents: {expected}" in r.stdout


def test_v4_idempotent_on_second_run(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    s = run_index(cfg, paths_only=True, full=False)
    assert s.files_changed == 0


def test_v5_dotfile_excludes_unconfigurable(tmp_root: Path):
    (tmp_root / ".weird").mkdir()
    (tmp_root / ".weird" / "leak.md").write_text("nope")
    cfg = load_config(tmp_root)
    cfg.exclude_paths = []
    run_index(cfg, paths_only=True, full=False)
    r = _run("search", "leak.md", "--paths", "--fts", cwd=tmp_root)
    assert ".weird" not in r.stdout


def test_v6_fts_returns_known_phrase(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    r = _run("search", "alpha topic", "--fts", "--paths", cwd=tmp_root)
    assert r.returncode == 0
    assert "alpha.md" in r.stdout


@pytest.mark.embed
def test_v7_chunks_have_embeddings(tmp_root: Path):
    pytest.importorskip("fastembed")
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=False, full=False)
    r = _run("status", cwd=tmp_root)
    assert "chunks: 0" not in r.stdout


@pytest.mark.embed
def test_v8_semantic_paraphrase_recall(tmp_root: Path):
    pytest.importorskip("fastembed")
    (tmp_root / "notes" / "es.md").write_text(
        "---\ntype: note\n---\n\nLa inclusión bancaria en la isla mejoró notablemente.\n"
    )
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=False, full=False)
    r = _run(
        "search", "banking inclusion in the island", "--semantic", "--paths", cwd=tmp_root
    )
    assert "es.md" in r.stdout


@pytest.mark.slow
def test_v10_atomicity_kill_mid_run(tmp_root: Path):
    """Spawn `mira index`, SIGKILL it, run again; second run must complete clean."""
    import os
    import signal
    import time

    cfg = load_config(tmp_root)
    for i in range(40):
        (tmp_root / "notes" / f"big{i}.md").write_text("para " + "w " * 400 + "\n\n" * 5)
    proc = subprocess.Popen(
        [sys.executable, "-m", "mira.cli", "index", "--paths-only"],
        cwd=tmp_root,
    )
    time.sleep(0.2)
    os.kill(proc.pid, signal.SIGKILL)
    proc.wait()
    s = run_index(cfg, paths_only=True, full=False)
    assert s.skipped is False
    assert cfg.db_path.is_file()


def test_v12_agent_json_smoke(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    r = _run("search", "alpha", "--json", "--fts", cwd=tmp_root)
    data = json.loads(r.stdout)
    assert isinstance(data, list)
    assert any("alpha.md" in d["path"] for d in data)
