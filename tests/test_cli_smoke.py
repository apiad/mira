"""Smoke tests for the mira console script."""
import subprocess
import sys


def test_mira_help_lists_all_commands():
    r = subprocess.run(
        [sys.executable, "-m", "mira.cli", "--help"],
        capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    out = r.stdout
    for cmd in ("init", "index", "search", "status", "reset", "config"):
        assert cmd in out, f"missing command in --help: {cmd}"
