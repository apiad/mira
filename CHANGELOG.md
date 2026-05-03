# Changelog

## [0.1.0] - 2026-05-03

### Initial release

Lifted from `claude-toolkit/src/claude_toolkit/mira/` into a standalone
repo, per design doc
`vault/Atlas/Architecture/2026-05-03-microcli-app-mosaico-mira-split-design.md`
and the earlier vault-search design
`vault/Atlas/Architecture/2026-05-02-mira-vault-search-design.md`.

### Features
- `mira init`, `mira index`, `mira search`, `mira status`, `mira reset`,
  `mira config` — full surface of the original tool, byte-identical CLI
  contract.
- Exposed as a microcli `App` for mounting under parent CLIs (e.g.
  `claude-toolkit mira …`).
- systemd timer units (`mira-fast@`, `mira-slow@`) shipped under
  `systemd/`.
