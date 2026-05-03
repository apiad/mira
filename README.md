# mira

> Structure-agnostic FTS + semantic search & retrieval CLI for plain-text /
> markdown trees.

`mira` indexes a directory tree of markdown / text files and lets you
search it with full-text search, semantic search, or a hybrid RRF merge —
no assumed folder layout, no required schema, just a `.mira.yaml` config
next to your content.

Designed for agent workflows: stable JSON output (`--json`), path-only
output (`--paths`), filter by frontmatter (`--kind`, `--tag`), filter by
glob (`--path-glob`), filter by mtime (`--since` / `--until`).

## Install

```bash
uv tool install mira-search
# or
pipx install mira-search
```

## Quick start

```bash
cd /path/to/your/notes
mira init                                # writes a starter .mira.yaml
mira index                               # build the index (.mira.db sits next to .mira.yaml)
mira search "query terms"                # human output
mira search "query" --json --top-k 5     # agent output
mira search "query" --paths              # paths only, one per line
```

## Commands

- `mira init` — write a starter `.mira.yaml` in the current directory.
- `mira index` — build / refresh the index (incremental by default).
  - `--full` re-embeds everything.
  - `--paths-only` skips the embedding step (FTS only).
- `mira search "query"` — search the indexed root.
- `mira status` — what's indexed, embedding model, file count, db size.
- `mira reset` — wipe `.mira.db`. Re-run `mira index` afterwards.
- `mira config` — print the resolved config.

## Systemd timers

`systemd/` ships a pair of user-level timer units that re-index a root on
a schedule. See `systemd/README.md` for installation.

## Mounting under another microcli app

`mira` exposes its `App` so a parent CLI can mount it:

```python
import microcli as m
from mira import app as mira_app

root = m.App(name="my-toolkit")
root.mount("mira", mira_app)
root.main()
# my-toolkit mira search "query" --json
```

## License

MIT.
