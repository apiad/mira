"""Starter .mira.yaml written by `mira init`. Comment-heavy, defaults inert."""

STARTER_YAML = """\
# mira config — see https://github.com/apiad/mira
#
# The directory holding this file is the indexed root; .mira.db sits next to it.
# Run `mira` from anywhere inside the tree — root is rediscovered each invocation.

# Embedding model. Multilingual default; override per-root if you want.
model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

include:
  # Whitelist of file extensions to index. Default: markdown only.
  extensions:
    - ".md"

exclude:
  # Gitignore-style globs, relative to this directory. ADD-ON to the
  # baseline rule "skip any path with a component starting with '.'"
  # (so .git, .obsidian, .venv, .cache, .mira.yaml, .mira.db are always skipped).
  paths: []
  # Skip files larger than this. 2 MB default — large files are usually data dumps.
  max_size_bytes: 2097152

chunk:
  # Target tokens per chunk for embedding. ~512 is the sweet spot for most embedders.
  target_tokens: 512
  # Overlap between adjacent chunks. 0 keeps things simple; raise if you have
  # long-form prose where chunk boundaries cut through arguments.
  overlap_tokens: 0
"""
