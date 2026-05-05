# System Design

Last updated: 2026-05-05

## Architecture Overview

The system is a microservices-based SRE playground designed for monitoring, AI analysis, auto-healing, and chaos engineering.

## Services

### API Gateway

Path: `app/gateway.py`

Responsibilities:

- Public entrypoint for users.
- Accept checkout requests.
- Forward order creation to Order Service.
- Return order status to clients.

### User Service

Path: `app/user_service.py`

Responsibilities:

- Provide user profile and status.
- Reject unknown users.
- Support order validation.

### Order Service

Path: `app/order_service.py`

Responsibilities:

- Validate users through User Service.
- Create order records.
- Call Payment Service for payment approval.
- Store orders in memory for Phase 1.

### Payment Service

Path: `app/payment_service.py`

Responsibilities:

- Simulate a failure-prone downstream dependency.
- Persist approved payments in PostgreSQL.
- Support configurable HTTP 503 injection with `PAYMENT_FAILURE_RATE`.
- Support latency injection with `PAYMENT_LATENCY_MS`.

### Database

PostgreSQL stores payment records in the `payments` table.

## Data Flow

1. User calls `POST /checkout` on API Gateway.
2. API Gateway calls `POST /orders` on Order Service.
3. Order Service calls `GET /users/{user_id}` on User Service.
4. Order Service calls `POST /payments` on Payment Service.
5. Payment Service writes payment data to PostgreSQL.
6. Response returns back through Order Service and API Gateway.

## Observability Flow

- Every service exposes `/metrics`.
- Prometheus scrapes each service.
- Services push structured logs to Loki when available.
- Grafana visualizes metrics and logs.

## Auto-Healing Flow

1. AI agent reads Prometheus metrics and Loki logs.
2. AI returns strict JSON decision.
3. Execution engine checks confidence and command allowlist.
4. Engine executes command only when allowed and not in dry-run mode.
5. Engine verifies recovery through a health endpoint.
6. Engine appends action details to persistent logs.

## Chaos Flow

1. Litmus operator watches ChaosEngine resources.
2. ChaosEngine targets an application by namespace, label, and kind.
3. Litmus runs the experiment pod.
4. Prometheus and Loki capture impact.
5. AI agent analyzes metrics/logs and chooses investigate/restart/scale/config action.
6. Recovery is validated through rollout status and `/health`.
7. RCA is appended to `ai-context/INCIDENTS.md`.

## First Verified Chaos Experiment

- Experiment: `pod-delete`
- Target: `api-gateway`
- Namespace: `ai-sre-chaos`
- Result: `Pass`
- Recovery: API Gateway pod was recreated and `/health` returned healthy.

## RCA Server (Phase 10)

Path: `ai_agent/rca_server.py`

Responsibilities:

- Read `ai_agent_actions.log` and expose all AI decisions as JSON.
- Provide aggregated statistics (severity, action types, outcomes, avg confidence).
- Expose `ai-context/INCIDENTS.md` as a REST endpoint.
- Render a dark-themed HTML report at `GET /rca/html`.

Run: `uvicorn rca_server:rca_app --host 0.0.0.0 --port 8080`

## CI/CD Pipeline (Phase 9)

Path: `.github/workflows/ci.yml`

Steps on every push/PR to main:

1. Python 3.13 setup with pip cache
2. Install app + test + agent dependencies
3. Syntax check with compileall
4. pytest with coverage report
5. Docker Compose config validation
6. Docker image build
7. Gateway smoke test in a real container

## Grafana Provisioning

Path: `grafana-provisioning/`

Auto-loads on Grafana startup:
- `datasources/datasources.yaml` — Prometheus (default) + Loki
- `dashboards/provider.yaml` — dashboard file scanner
- `dashboards/sre-dashboard.json` — pre-built SRE dashboard (uid: sre-main)

## Loki Label Convention

Services push logs with `job=<service_name>`:
- `api_gateway`, `order_service`, `payment_service`, `user_service`

AI agent queries: `{job=~"api_gateway|order_service|payment_service|user_service"}`

