from __future__ import annotations
from pathlib import Path

from mira.parser import parse_file, sha256_bytes


def _write(p: Path, text: str) -> Path:
    p.write_text(text)
    return p


def test_parse_with_frontmatter(tmp_path: Path):
    p = _write(
        tmp_path / "a.md",
        "---\ntype: note\ntags: [x, y]\n---\n\n# heading\n\nbody\n",
    )
    parsed = parse_file(p)
    assert parsed.frontmatter == {"type": "note", "tags": ["x", "y"]}
    assert parsed.kind == "note"
    assert parsed.tags == ["x", "y"]
    assert parsed.body.strip().startswith("# heading")
    assert parsed.size == p.stat().st_size
    assert parsed.sha256 == sha256_bytes(p.read_bytes())


def test_parse_without_frontmatter(tmp_path: Path):
    p = _write(tmp_path / "b.md", "# just a body\n\nhello\n")
    parsed = parse_file(p)
    assert parsed.frontmatter == {}
    assert parsed.kind is None
    assert parsed.tags == []
    assert parsed.body.startswith("# just a body")


def test_parse_malformed_frontmatter_falls_back(tmp_path: Path):
    p = _write(tmp_path / "c.md", "---\n: this is: invalid yaml :\n---\nbody\n")
    parsed = parse_file(p)
    # Malformed → frontmatter is empty, body keeps whole file content.
    assert parsed.frontmatter == {}
    assert "body" in parsed.body


def test_tags_normalised_to_list_of_strings(tmp_path: Path):
    p = _write(tmp_path / "d.md", "---\ntags: 'singletag'\n---\nx\n")
    assert parse_file(p).tags == ["singletag"]
