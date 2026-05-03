from typing import Annotated

import microcli as m

from mira import app

from mira.config import discover_and_load


@app.command
def reset(yes: Annotated[bool, "Required confirmation flag"] = False) -> None:
    """Wipe the index. Requires --yes."""
    if not yes:
        m.fail("refusing without --yes; nothing was deleted")
        return
    try:
        cfg = discover_and_load()
    except FileNotFoundError as e:
        m.fail(str(e))
        return
    if cfg.db_path.is_file():
        cfg.db_path.unlink()
        m.ok(f"deleted {cfg.db_path}")
    else:
        m.info(f"no db at {cfg.db_path}")
