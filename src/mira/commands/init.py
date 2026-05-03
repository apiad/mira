from pathlib import Path
import microcli as m

from mira import app

from mira._init_template import STARTER_YAML
from mira.config import CONFIG_FILENAME


@app.command
def init() -> None:
    """Write a starter .mira.yaml in the current directory."""
    target = Path.cwd() / CONFIG_FILENAME
    if target.exists():
        m.fail(f"{target} already exists; refusing to overwrite")
        return
    target.write_text(STARTER_YAML)
    m.ok(f"wrote {target}")
    m.info("next: `mira index` to build the index, then `mira search '<query>'`")
