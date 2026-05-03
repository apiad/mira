"""Shared fixtures for mira tests."""
from __future__ import annotations
from pathlib import Path
import textwrap
import pytest


@pytest.fixture
def tmp_root(tmp_path: Path) -> Path:
    """A temp directory with a .mira.yaml at the top and a few markdown files."""
    (tmp_path / ".mira.yaml").write_text(
        "model: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2\n"
    )
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "alpha.md").write_text(
        textwrap.dedent(
            """\
            ---
            type: note
            tags: [demo, alpha]
            ---

            # Alpha

            Some content about alpha topic.
            """
        )
    )
    (tmp_path / "notes" / "beta.md").write_text("# Beta\n\nBody.\n")
    (tmp_path / "drafts").mkdir()
    (tmp_path / "drafts" / "skip-me.md").write_text("draft\n")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("not indexed\n")
    return tmp_path
