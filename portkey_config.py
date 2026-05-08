"""Resolve Portkey x-portkey-config value from env (id, inline JSON, or JSON file)."""

from __future__ import annotations

import json
import os
from pathlib import Path

_ROOT = Path(__file__).resolve().parent


def _resolve_config_path(raw: str) -> Path:
    p = Path(raw.strip())
    if not p.is_absolute():
        p = _ROOT / p
    return p


def _normalize_config_for_header(raw: str) -> str:
    """HTTP headers cannot contain newlines; minify JSON configs to one line."""
    text = raw.strip()
    if not text.startswith("{"):
        return text
    try:
        parsed = json.loads(text)
        return json.dumps(parsed, separators=(",", ":"), ensure_ascii=False)
    except json.JSONDecodeError:
        return text


def portkey_config_header_value() -> str:
    """Return the string to send as ``x-portkey-config`` (config slug or minified JSON).

    The open-source gateway expects JSON configs as a **single-line** string in the header
    (not base64). Slugs like ``pc-...`` are sent as-is.
    """
    config_id = os.environ.get("PORTKEY_CONFIG_ID", "").strip()
    if config_id:
        return config_id
    inline = os.environ.get("PORTKEY_CONFIG_JSON", "").strip()
    if inline:
        return _normalize_config_for_header(inline)
    file_env = os.environ.get("PORTKEY_CONFIG_FILE", "").strip()
    if not file_env:
        return ""
    path = _resolve_config_path(file_env)
    if not path.is_file():
        return ""
    return _normalize_config_for_header(path.read_text(encoding="utf-8"))


def has_portkey_config_attached() -> bool:
    return bool(portkey_config_header_value())
