from __future__ import annotations
from pathlib import Path

import pytest

from mira import config as cfg


def test_discover_root_finds_innermost(tmp_path: Path):
    outer = tmp_path / "outer"
    inner = outer / "inner"
    deep = inner / "a" / "b"
    deep.mkdir(parents=True)
    (outer / ".mira.yaml").write_text("")
    (inner / ".mira.yaml").write_text("")
    assert cfg.discover_root(deep) == inner


def test_discover_root_returns_none_when_absent(tmp_path: Path):
    assert cfg.discover_root(tmp_path) is None


def test_load_config_applies_defaults(tmp_root: Path):
    c = cfg.load_config(tmp_root)
    assert c.root == tmp_root
    assert c.db_path == tmp_root / ".mira.db"
    assert c.model == "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    assert c.include_extensions == [".md"]
    assert c.exclude_paths == []
    assert c.max_size_bytes == 2 * 1024 * 1024
    assert c.chunk_target_tokens == 512


def test_env_overrides_yaml(tmp_root: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MIRA_MODEL", "bge-m3-override")
    c = cfg.load_config(tmp_root)
    assert c.model == "bge-m3-override"


import subprocess
import sys


def test_mira_init_writes_starter_yaml(tmp_path):
    r = subprocess.run(
        [sys.executable, "-m", "mira.cli", "init"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    yaml_path = tmp_path / ".mira.yaml"
    assert yaml_path.is_file()
    text = yaml_path.read_text()
    assert "model:" in text
    assert "include:" in text
    assert "exclude:" in text


def test_mira_init_refuses_to_overwrite(tmp_path):
    (tmp_path / ".mira.yaml").write_text("# pre-existing\n")
    r = subprocess.run(
        [sys.executable, "-m", "mira.cli", "init"],
        cwd=tmp_path, capture_output=True, text=True,
    )
    assert r.returncode != 0
    assert (tmp_path / ".mira.yaml").read_text() == "# pre-existing\n"
