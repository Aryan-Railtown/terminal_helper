"""`sage viz`: browse sage's run logs in the Railtracks visualizer, from any folder."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

BETA_URL = "http://localhost:3031"
STABLE_URL = "http://localhost:3030"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sage viz",
        description="Open the Railtracks visualizer on sage's run logs. Ctrl+C stops it.",
    )
    parser.add_argument("--stable", action="store_true", help=f"use the stable UI ({STABLE_URL})")
    parser.add_argument("--update", action="store_true", help="download the latest UI first")
    parser.add_argument("--debug", action="store_true", help="log each API request")
    return parser.parse_args(argv)


def railtracks_cmd(*args: str) -> list[str]:
    return [sys.executable, "-m", "railtracks.cli", *args]


def viz_env(home: Path) -> dict[str, str]:
    # An explicit RAILTRACKS_HOME beats any .env railtracks finds in the cwd (it never overrides).
    # UTF-8 because railtracks prints emoji, which crash a cp1252 Windows console.
    return {**os.environ, "RAILTRACKS_HOME": str(home), "PYTHONIOENCODING": "utf-8"}


def main(argv: list[str], home: Path) -> int:
    args = parse_args(argv)
    logs = home / ".railtracks"
    if not logs.exists():
        print(f"sage: no run logs yet in {logs}. Ask sage something first.", file=sys.stderr)
        return 1
    mode = [] if args.stable else ["--beta"]
    env = viz_env(home)
    try:
        if args.update and subprocess.call(railtracks_cmd("update", *mode), env=env) != 0:
            return 1
        url = STABLE_URL if args.stable else BETA_URL
        print(f"sage: serving {logs} at {url} (Ctrl+C to stop)", file=sys.stderr)
        return subprocess.call(railtracks_cmd("viz", *mode, *(["--debug"] if args.debug else [])), env=env)
    except KeyboardInterrupt:
        return 0
