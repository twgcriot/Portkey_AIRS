# Portkey Gateway demo (local)

Minimal Flask UI that sends **OpenAI-compatible** chat requests to the **Portkey AI Gateway** running locally, which forwards to **Ollama**.

Flow: **Browser → Flask (`:5001`) → Portkey (`:8787/v1`) → Ollama (`:11434`)**.

## Prerequisites

- **Docker** (for the gateway image) _or_ run the gateway with `npx @portkey-ai/gateway` ([quickstart](https://portkey-ai-gateway.mintlify.app/quickstart)).
- **Ollama** with a model pulled, e.g. `ollama pull gemma3:1b`.
- **Python 3.9+** recommended.

## Setup

```bash
# From the PortkeyDEMO directory:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp cursor.env.example cursor.env
# Edit cursor.env if your gateway URL, Ollama host, or model name differ.
```

## Run

**Terminal 1 — Portkey gateway** (pick one)

With **Docker** (Docker Desktop must be running on macOS so `docker.sock` exists):

```bash
chmod +x run_gateway.sh run_gateway_npx.sh
./run_gateway.sh
```

Without Docker — uses **Node** (`npx` downloads the gateway once):

```bash
chmod +x run_gateway_npx.sh
./run_gateway_npx.sh
```

Or manually: `npx @portkey-ai/gateway`

Gateway listens on **http://localhost:8787/v1**. Console: **http://localhost:8787/public/**.

### “failed to connect to the docker API … docker.sock … no such file”

The Docker **daemon** is not running (or Docker Desktop is not installed).

1. **Easiest:** use `./run_gateway_npx.sh` instead of `./run_gateway.sh`.
2. **Or** open **Docker Desktop**, wait until it is fully started, then run `./run_gateway.sh` again.

**Terminal 2 — Web UI**

```bash
chmod +x run_ui.sh
./run_ui.sh
```

Open **http://localhost:5001**.

Stop (if you used the Docker script with the `portkey-gateway` name):

```bash
chmod +x shutdown.sh
./shutdown.sh
```

If you started the gateway with `npx` or `./run_gateway_npx.sh`, stop it with **Ctrl+C** in that terminal (`shutdown.sh` only stops the named Docker container).

## Local gateway vs Portkey Cloud

- **Local gateway** (`PORTKEY_GATEWAY_URL=http://localhost:8787/v1`): HTTP goes to a process **on your machine**. Use this with **Ollama on localhost**. Your **online Portkey org** (configs, guardrails, dashboard) is still tied in via **`PORTKEY_API_KEY`** on each request — you are not “off” Portkey; you’re using the **data plane** locally and the **control plane** in the cloud.
- **Portkey Cloud** (`PORTKEY_GATEWAY_URL=https://api.portkey.ai/v1`): HTTP goes to **Portkey’s servers**. They **cannot** open `http://localhost:11434` on your laptop. For cloud + Ollama, expose Ollama with a **public URL** (e.g. ngrok) and set **`OLLAMA_HOST`** to that, or use a **cloud LLM** (OpenAI, etc.) instead of Ollama.

The web UI subtitle shows the active **`PORTKEY_GATEWAY_URL`**. If you aim at Cloud with localhost Ollama, an orange banner explains the mismatch.

## Configuration (`cursor.env`)

 **`app.py` and `test_proxy.py` load `cursor.env` automatically** from the project directory (**values in `cursor.env` override** variables already exported in your shell so edits to the file always apply). You can still `source cursor.env` before `run_ui.sh` if you prefer.

**Prisma AIRS:** Put `PANW_PRISMA_AIRS_API_KEY` and `PANW_PRISMA_AIRS_PROFILE_NAME` in `cursor.env` (same names as the LiteLLM demo). Portkey’s gateway does not read those keys from this app; use them when you **paste the API key** into Portkey **Settings → Integrations** and when you set **Profile Name** on the PANW Prisma AIRS guardrail. That way one file holds all secrets for copy/paste and for other tools.

| Variable | Default | Purpose |
|----------|---------|---------|
| `PORTKEY_GATEWAY_URL` | `http://localhost:8787/v1` | **HTTP target:** local `8787` for laptop Ollama; use `https://api.portkey.ai/v1` only with a **public** model/Ollama URL, not `localhost` Ollama. |
| `PORTKEY_API_KEY` | _(empty)_ | **Required for Prisma AIRS** and other Portkey-managed guardrails ([API keys](https://app.portkey.ai/api-keys)) |
| `PORTKEY_CONFIG_ID` | _(empty)_ | **Configs** page slug **`pc-...`** only. Not a guardrail id (`pg-...` / `gr-...`). If set, overrides `PORTKEY_CONFIG_FILE`. |
| `PORTKEY_CONFIG_JSON` | _(empty)_ | Inline JSON string for `x-portkey-config` |
| `PORTKEY_CONFIG_FILE` | _(empty)_ | Path to a JSON file (e.g. `portkey.config.json`); used if ID and inline JSON are unset |
| `PANW_PRISMA_AIRS_API_KEY` | _(empty)_ | Prisma AIRS API key ([Strata](https://apps.paloaltonetworks.com/)) — use when configuring Portkey’s Prisma integration; stored in `cursor.env` for one-place secrets |
| `PANW_PRISMA_AIRS_PROFILE_NAME` | _(empty)_ | Security profile name — use as **Profile Name** when creating the PANW Prisma AIRS guardrail in Portkey |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama base URL (no `/v1`) |
| `OLLAMA_MODEL` | `gemma3:1b` | Model id for the request body |

## Palo Alto Prisma AIRS (via Portkey)

Portkey supports **PANW Prisma AIRS** as a first-class guardrail (prompt + response scanning). Setup is done in the **Portkey cloud dashboard**, not in Ollama or this Flask repo alone.

1. **Prisma AIRS:** Onboard in [Strata Cloud Manager](https://www.strata.paloaltonetworks.com/), create a **Security Profile**, note the **Profile Name**, and create an API key.
2. **Portkey:** In [Settings → Integrations](https://app.portkey.ai/), add **Palo Alto Networks Prisma AIRS** credentials.
3. **Guardrails:** [Guardrails → Create](https://app.portkey.ai/) → **PANW Prisma AIRS Guardrail** → set **Profile Name** (and optional AI model / app user). Save and copy the **Guardrail ID(s)**.
4. **Config:** Create a [Gateway config](https://portkey.ai/docs/product/ai-gateway/configs) that references those checks, for example:
   ```json
   {
     "input_guardrails": ["gr-xxxxxxxx"],
     "output_guardrails": ["gr-yyyyyyyy"]
   }
   ```
   Save and copy the **Config ID** (`pc-...`), or paste the JSON into `PORTKEY_CONFIG_JSON`.
5. **This demo:** Set `PORTKEY_API_KEY` in `cursor.env`, and attach a config via `PORTKEY_CONFIG_ID`, `PORTKEY_CONFIG_JSON`, or `PORTKEY_CONFIG_FILE` (e.g. `portkey.config.json`). The app sends `x-portkey-api-key` and `x-portkey-config` on every gateway request.

Official steps: [Palo Alto Prisma AIRS + Portkey](https://portkey.ai/docs/integrations/guardrails/palo-alto-panw-prisma). Palo Alto reference: [prisma-airs-integrations / Portkey](https://github.com/PaloAltoNetworks/prisma-airs-integrations/blob/main/Portkey/README.md).

**Limits (from vendor docs):** scanning applies to full request/response; **streaming** completions with guardrails may not be supported the same way. Tool-call scanning may be limited — see Portkey/PANW docs.

### Guardrails not blocking / not running — checklist

1. **`x-portkey-config` must be valid in HTTP** — multiline JSON in a header is invalid. This repo **minifies** JSON from `portkey.config.json` before sending (single line). Restart the Flask app after changing the file.
2. **Prefer a saved Config ID** — In the Portkey UI, create a full config that includes your guardrails, then set `PORTKEY_CONFIG_ID=pc-...` in `cursor.env`. That often behaves more reliably than a hand-rolled JSON file with only `input_guardrails` / `output_guardrails`.
3. **`PORTKEY_API_KEY`** must be from the **same org** where the guardrail and Prisma integration were created.
4. **Developer (free) vs Production** — Partner guardrails (PANW Prisma) may require a **Production** (or higher) plan; Developer tier may be limited to **BASIC** guardrails. If the guardrail cannot be created or never fires, confirm your plan in Portkey.
5. **Prisma integration** — Palo Alto credentials must be saved under **Settings → Integrations**; the guardrail’s profile name must match Strata.
6. **Local gateway vs hosted** — If the open-source gateway still does not evaluate partner guardrails, set `PORTKEY_GATEWAY_URL=https://api.portkey.ai/v1` temporarily and retry (same headers). That confirms whether the issue is local-gateway–specific.
7. **Policy** — A prompt must actually violate your Prisma profile rules for AIRS to **block**; benign prompts will pass even when guardrails are working.
8. **`PORTKEY_CONFIG_ID` vs guardrail ids** — Only **`pc-...`** (saved *Config*) belongs in `PORTKEY_CONFIG_ID`. Put **`pg-...` / `gr-...`** (*guardrail*) ids inside JSON (`portkey.config.json` or `PORTKEY_CONFIG_JSON`). If you set a guardrail id in `PORTKEY_CONFIG_ID`, the gateway returns “Invalid config” and ignores your JSON file.

## curl example (Ollama only)

```bash
curl http://localhost:8787/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "x-portkey-provider: ollama" \
  -H "x-portkey-custom-host: http://localhost:11434" \
  -d '{
    "model": "gemma3:1b",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

**With Prisma / Portkey config** (add your values):

```bash
curl http://localhost:8787/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "x-portkey-api-key: $PORTKEY_API_KEY" \
  -H "x-portkey-config: $PORTKEY_CONFIG_ID" \
  -H "x-portkey-provider: ollama" \
  -H "x-portkey-custom-host: http://localhost:11434" \
  -d '{
    "model": "gemma3:1b",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

## Tests

With gateway and Ollama running:

```bash
source venv/bin/activate
# Optional: source cursor.env (loads PORTKEY_API_KEY / config for gated tests)
python test_proxy.py
```

The third test does **not** require guardrails to block unless you configure Prisma/Portkey policy to do so.

## Project layout

- `portkey.config.json.example` — Template for `PORTKEY_CONFIG_FILE` (copy to `portkey.config.json`, edit `gr-...` IDs)
- `portkey_config.py` — Resolves which config is sent on each request
- `templates/index.html` — Browser UI
- `run_gateway.sh` / `run_gateway_npx.sh` / `run_ui.sh` / `shutdown.sh` — Convenience scripts
- `test_proxy.py` — Smoke tests
