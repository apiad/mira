# mira systemd timers

Two user timers index a given root on a schedule:

- `mira-fast@.timer` — every 60s, runs `mira index --paths_only`.
- `mira-slow@.timer` — every 5 min, runs `mira index` (with embeddings).

## Install

1. Symlink the unit files into `~/.config/systemd/user/`:

   ```bash
   for u in mira-fast@.service mira-fast@.timer mira-slow@.service mira-slow@.timer; do
     ln -sf "$PWD/systemd/$u" "$HOME/.config/systemd/user/$u"
   done
   systemctl --user daemon-reload
   ```

2. Pick the absolute root path you want indexed and `systemd-escape` it:

   ```bash
   ROOT=/home/apiad/Workspace/vault
   ESC=$(systemd-escape "$ROOT")
   mkdir -p "$HOME/.config/mira/$ESC"
   ln -sfn "$ROOT" "$HOME/.config/mira/$ESC/root"
   ```

   The unit's `WorkingDirectory=%h/.config/mira/%i/root` resolves there.
   `mira` rediscovers the root by walking up from `WorkingDirectory`.

3. Enable + start the timers for that root:

   ```bash
   systemctl --user enable --now "mira-fast@${ESC}.timer"
   systemctl --user enable --now "mira-slow@${ESC}.timer"
   ```

4. Tail logs:

   ```bash
   journalctl --user -u "mira-slow@${ESC}.service" -f
   ```

Each instance has its own DB (next to its `.mira.yaml`), so multiple roots
coexist without coordination.
