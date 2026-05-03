"""Root discovery + config schema + resolution order.

Resolution order (first wins):
  1. CLI flag (handled by the caller; passes overrides into load_config)
  2. Env var (MIRA_ROOT, MIRA_DB, MIRA_MODEL)
  3. .mira.yaml at the discovered root
  4. Built-in defaults
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

CONFIG_FILENAME = ".mira.yaml"
DB_FILENAME = ".mira.db"

DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_EXTENSIONS = [".md"]
DEFAULT_MAX_SIZE = 2 * 1024 * 1024  # 2 MB
DEFAULT_CHUNK_TARGET = 512
DEFAULT_CHUNK_OVERLAP = 0


@dataclass
class Config:
    root: Path
    db_path: Path
    model: str
    include_extensions: list[str]
    exclude_paths: list[str]
    max_size_bytes: int
    chunk_target_tokens: int
    chunk_overlap_tokens: int

    def to_dict(self) -> dict:
        return {
            "root": str(self.root),
            "db_path": str(self.db_path),
            "model": self.model,
            "include": {"extensions": list(self.include_extensions)},
            "exclude": {
                "paths": list(self.exclude_paths),
                "max_size_bytes": self.max_size_bytes,
            },
            "chunk": {
                "target_tokens": self.chunk_target_tokens,
                "overlap_tokens": self.chunk_overlap_tokens,
            },
        }


def discover_root(start: Path) -> Optional[Path]:
    """Walk upward from `start` and return the innermost dir holding `.mira.yaml`."""
    p = start.resolve()
    while True:
        if (p / CONFIG_FILENAME).is_file():
            return p
        if p.parent == p:
            return None
        p = p.parent


def load_config(root: Path, *, overrides: Optional[dict] = None) -> Config:
    """Build a Config for an already-discovered root.

    overrides: dict from CLI flags; keys mirror Config fields (e.g. {"model": "..."}).
    """
    yaml_path = root / CONFIG_FILENAME
    raw = {}
    if yaml_path.is_file():
        with yaml_path.open("r", encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

    model = (
        (overrides or {}).get("model")
        or os.environ.get("MIRA_MODEL")
        or raw.get("model")
        or DEFAULT_MODEL
    )

    db_override = (overrides or {}).get("db_path") or os.environ.get("MIRA_DB")
    db_path = Path(db_override).resolve() if db_override else (root / DB_FILENAME)

    include = raw.get("include") or {}
    exclude = raw.get("exclude") or {}
    chunk = raw.get("chunk") or {}

    return Config(
        root=root,
        db_path=db_path,
        model=model,
        include_extensions=list(include.get("extensions") or DEFAULT_EXTENSIONS),
        exclude_paths=list(exclude.get("paths") or []),
        max_size_bytes=int(exclude.get("max_size_bytes") or DEFAULT_MAX_SIZE),
        chunk_target_tokens=int(chunk.get("target_tokens") or DEFAULT_CHUNK_TARGET),
        chunk_overlap_tokens=int(chunk.get("overlap_tokens") or DEFAULT_CHUNK_OVERLAP),
    )


def discover_and_load(start: Optional[Path] = None, *, overrides: Optional[dict] = None) -> Config:
    """Convenience: walk up from start (or $PWD), then load config. Raises FileNotFoundError if no root."""
    root_override = (overrides or {}).get("root") or os.environ.get("MIRA_ROOT")
    if root_override:
        root = Path(root_override).resolve()
        if not (root / CONFIG_FILENAME).is_file():
            raise FileNotFoundError(
                f"--root/MIRA_ROOT={root} but no {CONFIG_FILENAME} there"
            )
    else:
        root = discover_root(start or Path.cwd())
        if root is None:
            raise FileNotFoundError(
                f"no {CONFIG_FILENAME} found in $PWD or any parent. "
                f"Run `mira init` to create one here."
            )
    return load_config(root, overrides=overrides)
