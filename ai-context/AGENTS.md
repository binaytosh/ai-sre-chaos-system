# AI SRE Chaos System Agent Rules

Last updated: 2026-05-06

## Mission

Build and maintain a production-oriented AI-powered SRE system with microservices, monitoring, autonomous healing, Litmus Chaos, RCA generation, CI/CD, and persistent memory.

## Core Agent Pipeline

Every autonomous remediation must follow:

INPUT -> ANALYSIS -> DECISION -> ACTION -> VERIFICATION -> MEMORY UPDATE

## Required AI Decision JSON

The AI agent must produce only this JSON shape:

```json
{
  "issue": "short description",
  "root_cause": "cause",
  "severity": "low | medium | high | critical",
  "recommended_fix": "explanation",
  "action_type": "restart | scale | config_change | investigate",
  "command": "exact executable command",
  "confidence": 0-100
}
```

## Safety Rules

- Execute commands only when `confidence > 80`.
- Default to dry-run mode through `DRY_RUN=true`.
- Only allow known Kubernetes remediation commands.
- Always log actions to `ai_agent_actions.log`.
- Always verify service health after execution.
- Never let Loki or observability failures break application traffic.

## Current Tech Stack

- Python 3.13
- FastAPI 0.118.0
- Docker Compose (with postgres healthcheck)
- PostgreSQL 16
- Prometheus v2.48.0
- Grafana 10.4.0 (auto-provisioned datasources + SRE dashboard)
- Loki 3.0.0 + Promtail (Loki NodePort 30100 exposed for agent)
- Kubernetes manifests under `k8s/`
- OpenRouter LLM API in `ai_agent/agent.py` (raw HTTP, no openai SDK)
- RCA Report Server in `ai_agent/rca_server.py`
- CI/CD via GitHub Actions at `.github/workflows/ci.yml`
- Tests via pytest in `tests/`

## Coding Standards

- Keep service code beginner-friendly and explicit.
- Prefer small modules with clear service ownership.
- Every service must expose `/health` and `/metrics`.
- Use environment variables for service URLs and runtime controls.
- Keep failure injection configurable for chaos testing.
- Update `ai-context/` after every meaningful task.
- Use FastAPI `lifespan` context manager — NOT `@app.on_event("startup")`.
- Never import packages that are not used.

## Architecture Rule

The runtime service flow is:

User -> API Gateway -> Order Service -> Payment Service -> PostgreSQL

The Order Service also calls the User Service to validate the user before payment.

## Loki Label Convention

Services push logs with label `job=<service_name>` (e.g., `job=payment_service`).
The AI agent queries: `{job=~"api_gateway|order_service|payment_service|user_service"}`.
Never query `job="fastapi-app"` — that label does not exist.

## RCA Server

Run separately on port 8080:

```powershell
cd ai_agent
uvicorn rca_server:rca_app --host 0.0.0.0 --port 8080
```

Endpoints: GET /rca | GET /rca/summary | GET /rca/incidents | GET /rca/html
