import json
from typing import Annotated
import microcli as m

from mira import app

from mira.config import discover_and_load


@app.command
def config(
    root: Annotated[str, "Override root (skip discovery)"] = "",
    json_out: Annotated[bool, "JSON instead of YAML-ish text"] = False,
) -> None:
    """Print the resolved config (root, db, model, excludes)."""
    overrides = {"root": root} if root else None
    try:
        cfg = discover_and_load(overrides=overrides)
    except FileNotFoundError as e:
        m.fail(str(e))
        return

    if json_out:
        m.ok(json.dumps(cfg.to_dict(), indent=2))
        return

    d = cfg.to_dict()
    m.ok(f"root: {d['root']}")
    m.info(f"db_path: {d['db_path']}")
    m.info(f"model: {d['model']}")
    m.info(f"include.extensions: {d['include']['extensions']}")
    m.info(f"exclude.paths: {d['exclude']['paths']}")
    m.info(f"exclude.max_size_bytes: {d['exclude']['max_size_bytes']}")
    m.info(f"chunk.target_tokens: {d['chunk']['target_tokens']}")
