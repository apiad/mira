"""mira — structure-agnostic search & retrieval CLI for plain-text/markdown trees.

The `App` instance lives here (rather than in cli.py) so it survives the
`python -m mira.cli` re-import dance — when cli.py runs as `__main__`,
this module is imported first and `app` already has its commands.
"""
import microcli as m

__version__ = "0.1.0"

app = m.App(
    name="mira",
    description="Structure-agnostic search & retrieval CLI for plain-text/markdown trees.",
    tour_source=__file__,
)

# Registration side effects: each command module decorates its CLI entry
# with `@app.command`. Imported here so any `import mira` populates the
# registry exactly once.
from .commands import (  # noqa: E402, F401
    init as _init,
    index as _index,
    search as _search,
    status as _status,
    reset as _reset,
    config as _config,
)

__all__ = ["app"]
