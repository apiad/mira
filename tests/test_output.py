from datetime import datetime, timezone

from mira.output import render_human, render_json, render_paths
from mira.search import Hit


def _hit():
    return Hit(
        rank=1,
        score=0.78,
        path="Atlas/Wiki/x.md",
        kind="wiki",
        tags=["a"],
        mtime=datetime(2026, 4, 30, tzinfo=timezone.utc).timestamp(),
        snippet="some excerpt",
    )


def test_render_human_includes_rank_path_score():
    out = render_human([_hit()])
    assert "#1" in out and "Atlas/Wiki/x.md" in out and "0.78" in out


def test_render_paths_one_per_line():
    out = render_paths([_hit(), _hit()])
    lines = [l for l in out.splitlines() if l.strip()]
    assert lines == ["Atlas/Wiki/x.md", "Atlas/Wiki/x.md"]


def test_render_json_is_valid_json():
    import json

    out = render_json([_hit()])
    data = json.loads(out)
    assert isinstance(data, list) and data[0]["path"] == "Atlas/Wiki/x.md"
