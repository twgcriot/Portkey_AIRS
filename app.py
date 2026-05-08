#!/usr/bin/env python3
"""Web UI demo: Flask → Portkey local gateway → Ollama."""

import json
import os
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Flask, jsonify, render_template, request

from env_loader import load_cursor_env
from portkey_config import has_portkey_config_attached, portkey_config_header_value

load_cursor_env()

# Portkey sits behind Cloudflare; default Python urllib User-Agent often gets HTTP 403 (error 1010).
_PORTKEY_USER_AGENT = "Mozilla/5.0 (compatible; PortkeyDEMO/1.0)"

app = Flask(__name__)

PORTKEY_GATEWAY_URL = os.environ.get("PORTKEY_GATEWAY_URL", "http://localhost:8787/v1").rstrip("/")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "gemma3:1b")


def cloud_gateway_local_ollama_warning() -> Optional[str]:
    """Hosted Portkey cannot call Ollama on the developer's localhost."""
    url = (os.environ.get("PORTKEY_GATEWAY_URL") or "").lower()
    host = (os.environ.get("OLLAMA_HOST") or "").lower()
    if "api.portkey.ai" not in url:
        return None
    if "localhost" in host or "127.0.0.1" in host:
        return (
            "PORTKEY_GATEWAY_URL is Portkey Cloud (api.portkey.ai), but OLLAMA_HOST is localhost. "
            "Traffic goes to Portkey’s servers, which cannot reach Ollama on your laptop. "
            "For local Ollama, use PORTKEY_GATEWAY_URL=http://localhost:8787/v1 (local gateway) — "
            "your PORTKEY_API_KEY still ties requests to your online Portkey org/configs. "
            "To use the cloud gateway with Ollama, expose Ollama publicly (e.g. ngrok) and set OLLAMA_HOST to that URL."
        )
    return None


def all_setup_warnings() -> Optional[str]:
    parts = [p for p in (guardrails_setup_warning(), cloud_gateway_local_ollama_warning()) if p]
    return "\n\n".join(parts) if parts else None


def guardrails_setup_warning() -> Optional[str]:
    """Explain missing Portkey config so Prisma/partner guardrails never run."""
    has_key = bool(os.environ.get("PORTKEY_API_KEY", "").strip())
    has_cfg = has_portkey_config_attached()
    if has_key and not has_cfg:
        return (
            "PORTKEY_API_KEY is set, but no Portkey config is attached "
            "(PORTKEY_CONFIG_ID, PORTKEY_CONFIG_JSON, or PORTKEY_CONFIG_FILE / portkey.config.json). "
            "Without x-portkey-config, guardrails (including PANW Prisma AIRS) are not applied."
        )
    if not has_key and has_cfg:
        return (
            "A Portkey config is set but PORTKEY_API_KEY is empty. "
            "The gateway needs your Portkey API key to resolve that config."
        )
    return None


def _portkey_request_headers() -> Dict[str, str]:
    h = {
        "Content-Type": "application/json",
        "User-Agent": _PORTKEY_USER_AGENT,
        "x-portkey-provider": "ollama",
        "x-portkey-custom-host": OLLAMA_HOST,
    }
    api_key = os.environ.get("PORTKEY_API_KEY", "").strip()
    if api_key:
        h["x-portkey-api-key"] = api_key
    cfg = portkey_config_header_value()
    if cfg:
        h["x-portkey-config"] = cfg
    return h


def chat_request(prompt: str, max_tokens: int = 256):
    """POST /chat/completions on Portkey. Returns (data, error, headers, status)."""
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
    }).encode()
    url = f"{PORTKEY_GATEWAY_URL}/chat/completions"
    req = Request(url, data=payload, headers=_portkey_request_headers(), method="POST")
    try:
        with urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode())
            headers = dict(resp.headers) if hasattr(resp, "headers") else {}
            return body, None, headers, resp.status
    except HTTPError as e:
        raw = e.read().decode()
        headers = dict(e.headers) if e.headers else {}
        try:
            err_data = json.loads(raw)
            return None, err_data, headers, e.code
        except json.JSONDecodeError:
            return None, {"error": {"message": raw}}, headers, e.code


def _header(headers: Dict[str, Any], name: str) -> str:
    for k, v in headers.items():
        if k.lower() == name.lower():
            return v or ""
    return ""


def extract_error_summary(obj: Dict[str, Any]) -> Dict[str, Any]:
    """Pick common error fields from a gateway error body for the UI."""
    keys = (
        "message", "type", "code", "param", "guardrail", "detail",
        # Prisma AIRS (PANW) / gateway guardrail payloads (when present)
        "scan_id", "report_id", "profile_name", "profile_id", "tr_id",
        "prompt_detected", "category",
    )
    merged: Dict[str, Any] = {}
    sources = [obj]
    err_nested = obj.get("error") if isinstance(obj.get("error"), dict) else None
    if err_nested:
        sources.append(err_nested)
    for src in sources:
        for k, v in src.items():
            if k in keys and v is not None and k not in merged:
                merged[k] = v
    return merged


@app.route("/")
def index():
    return render_template(
        "index.html",
        setup_warning=all_setup_warnings(),
        gateway_url=PORTKEY_GATEWAY_URL,
    )


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    prompt = data.get("prompt", "").strip()
    max_tokens = int(data.get("max_tokens", 256))

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    try:
        body, err, headers, status = chat_request(prompt, max_tokens)
    except URLError as e:
        return jsonify({
            "error": {"message": f"Gateway unreachable: {e.reason}"},
            "status": 503,
        }), 503

    trace_id = _header(headers, "x-portkey-trace-id")
    retry_count = _header(headers, "x-portkey-retry-attempt-count")
    cache_status = _header(headers, "x-portkey-cache-status")

    meta_bits = [f"trace={trace_id}"] if trace_id else []
    if retry_count:
        meta_bits.append(f"retries={retry_count}")
    if cache_status:
        meta_bits.append(f"cache={cache_status}")
    gateway_meta = ", ".join(meta_bits)

    note = all_setup_warnings()
    result = {
        "prompt": prompt,
        "status": status,
        "gateway_meta": gateway_meta,
        "trace_id": trace_id,
        "blocked": err is not None,
        "portkey_config_attached": has_portkey_config_attached(),
        "portkey_gateway_url": PORTKEY_GATEWAY_URL,
    }
    if note:
        result["setup_warning"] = note

    if err:
        result["error"] = err
        result["error_summary"] = extract_error_summary(err)
        return jsonify(result), 200

    content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
    result["content"] = content
    result["usage"] = body.get("usage")
    result["model"] = body.get("model")
    result["id"] = body.get("id")
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=False)
