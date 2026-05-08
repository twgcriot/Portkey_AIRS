"""Load `cursor.env` into the process environment."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional


def load_cursor_env(base_dir: Optional[Path] = None) -> None:
    """Parse KEY=value lines from ``cursor.env`` next to this package / ``base_dir``.

    - Skips blank lines and ``#`` comments.
    - Supports optional ``export `` prefix.
    - Values from the file **override** existing ``os.environ`` entries so ``cursor.env``
      in the repo wins over stale ``export`` variables in the parent shell.
    """
    root = base_dir if base_dir is not None else Path(__file__).resolve().parent
    path = root / "cursor.env"
    if not path.is_file():
        return
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ[key] = value
