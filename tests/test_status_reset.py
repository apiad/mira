from __future__ import annotations
import subprocess
import sys
from pathlib import Path

from mira.config import load_config
from mira.indexer import run_index


def _run(*args, cwd):
    return subprocess.run(
        [sys.executable, "-m", "mira.cli", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def test_status_reports_doc_count(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    r = _run("status", cwd=tmp_root)
    assert r.returncode == 0, r.stderr
    assert "documents:" in r.stdout
    assert "3" in r.stdout


def test_reset_requires_yes(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    r = _run("reset", cwd=tmp_root)
    assert r.returncode != 0
    assert cfg.db_path.is_file()


def test_reset_with_yes_wipes_db(tmp_root: Path):
    cfg = load_config(tmp_root)
    run_index(cfg, paths_only=True, full=False)
    assert cfg.db_path.is_file()
    r = _run("reset", "--yes", cwd=tmp_root)
    assert r.returncode == 0, r.stderr
    assert not cfg.db_path.exists()
