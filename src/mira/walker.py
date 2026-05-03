"""Recursive file walker.

Unconfigurable baseline: any path component starting with '.' is skipped.
Configurable: include.extensions whitelist, exclude.paths globs, max_size_bytes.
"""
from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Iterator

from mira.config import Config


def _has_dot_component(rel: Path) -> bool:
    return any(part.startswith(".") for part in rel.parts)


def _matches_any_glob(rel: Path, globs: list[str]) -> bool:
    s = str(rel).replace("\\", "/")
    for g in globs:
        if fnmatch.fnmatch(s, g):
            return True
        # Treat trailing-slash patterns and directory prefixes the same as `<dir>/**`.
        if g.endswith("/") and s.startswith(g):
            return True
        if not g.endswith("**") and not g.endswith("*"):
            if s == g or s.startswith(g.rstrip("/") + "/"):
                return True
    return False


def iter_indexable_files(cfg: Config) -> Iterator[Path]:
    """Yield absolute paths under cfg.root that pass all filters, in deterministic order."""
    exts = {e.lower() for e in cfg.include_extensions}
    excludes = list(cfg.exclude_paths)
    max_size = cfg.max_size_bytes

    for path in sorted(cfg.root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(cfg.root)
        if _has_dot_component(rel):
            continue
        if path.suffix.lower() not in exts:
            continue
        if excludes and _matches_any_glob(rel, excludes):
            continue
        try:
            if path.stat().st_size > max_size:
                continue
        except OSError:
            continue
        yield path
