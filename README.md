# Linux & Container Ops Agent

A production-ready, read-only Site Reliability Engineering (SRE) diagnostic API built with **FastAPI**, **Pydantic v2**, and **Google Gemini** (`google-genai`), packaged on **Red Hat UBI9** for **Podman** and **Docker** environments.

## Architecture

```text
+-------------------+       POST /api/v1/diagnose        +-------------------------+
|  SRE / Operator   | ---------------------------------> |      FastAPI App        |
|   (curl / UI)     | <--------------------------------- |  (Uvicorn ASGI Server)  |
+-------------------+      DiagnoseResponse (JSON)       +------------+------------+
                                                                      |
                                                                      v
+-------------------+       1. Function Declarations     +-------------------------+
|   Google Gemini   | <--------------------------------- |   Async Agent Loop      |
| (gemini-2.5-flash)| ---------------------------------> | (MAX_AGENT_STEPS = 5)   |
+-------------------+       2. Tool Call Requests        +------------+------------+
                                                                      |
                                                                      v
+-------------------+       Strict Regex & Allowlists    +-------------------------+
|  Podman / Docker  | <--------------------------------- |   Security Guardrails   |
|  systemd / Host   | ---------------------------------> |  subprocess.run(        |
+-------------------+       Read-Only stdout/stderr      |    shell=False)         |
                                                         +-------------------------+
```

## Security Guardrails

* **Zero Shell Execution:** All host commands invoke `subprocess.run([...], shell=False, timeout=10)` with explicit argument arrays.
* **Strict Input Validation:** Container names are validated against `^[a-zA-Z0-9_.-]+$`, status filters are checked against a fixed allowlist, and log tails are clamped between `1` and `500`.
* **Systemd Allowlist:** `inspect_systemd_unit` only permits units explicitly configured in `ALLOWED_SYSTEMD_UNITS`.
* **Non-Root UBI9 Container:** Built on `redhat.com` running under `USER 1001` with a read-only container socket mount.

## Quickstart

### 1. Local Development & Testing

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add your Gemini API key (OPENAI_API_KEY) to .env

pytest -v
uvicorn app.main:app --reload --port 8000
```

### 2. Run with Podman Compose (RHEL / Fedora)

```bash
# Ensure the user or rootful Podman socket is active
systemctl --user enable --now podman.socket

podman-compose up --build -d
```

### 3. Run with Docker Compose

Uncomment `- /var/run/docker.sock:/var/run/docker.sock:ro` in `compose.yaml` (and comment out the Podman socket), then run:

```bash
docker compose up --build -d
```

## API Usage

### Health Check

```bash
curl -s http://localhost:8000/health | jq
```

**Sample Health Response:**

```json
{
  "status": "healthy",
  "container_runtime": "podman",
  "model": "gemini-2.5-flash"
}
```

### Diagnose an Incident

```bash
curl -s -X POST http://localhost:8000/api/v1/diagnose \
  -H "Content-Type: application/json" \
  -d '{
    "query": "The payment-cache container keeps crashing. Find out why.",
    "environment": "production"
  }' | jq
```

**Sample Diagnosis Response:**

```json
{
  "status": "resolved",
  "severity": "high",
  "root_cause": "Container 'payment-cache' was terminated by the Linux OOM killer (Exit Code 137) after attempting to allocate a 512MB buffer beyond its memory limit.",
  "evidence": [
    "podman ps --all shows 'payment-cache' in state 'Exited (137) 2 minutes ago'.",
    "Container logs report: 'FATAL: Out of memory allocating 512MB buffer'."
  ],
  "recommended_actions": [
    "Increase the container memory limit (e.g., --memory=1g) in the deployment manifest.",
    "Configure Redis maxmemory and an eviction policy (such as allkeys-lru) below the container memory ceiling."
  ],
  "trace": [
    {
      "step": 1,
      "tool_name": "list_containers",
      "arguments": {"status": "all"},
      "output_preview": "CONTAINER ID  IMAGE           STATUS                      NAMES\n9f8e7d6c5b4a  redis:7-alpine  Exited (137) 2 minutes ago  payment-cache"
    },
    {
      "step": 2,
      "tool_name": "get_container_logs",
      "arguments": {"container_name": "payment-cache", "tail": 50},
      "output_preview": "2026-12-18T04:15:00Z FATAL: Out of memory allocating 512MB buffer"
    }
  ]
}
```
