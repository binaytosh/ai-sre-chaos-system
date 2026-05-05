# Incidents

## 2026-05-05 - Architecture Gap Found During Project Scan

Severity: medium

Root cause:

The existing project had a single FastAPI service while the target architecture requires API Gateway, User Service, Order Service, Payment Service, and a database.

Fix applied:

- Added separate FastAPI services for gateway, user, order, and payment.
- Added PostgreSQL to Docker Compose.
- Updated Prometheus to scrape all services.
- Updated AI agent execution safety and strict JSON handling.

Preventive action:

- Keep `ai-context/PROJECT_CONTEXT.md` current after each phase.
- Update Kubernetes manifests next so deployment matches the microservices architecture.

## 2026-05-05 - Intentional Payment Failure Injection

Severity: low

Root cause:

Payment Service now has `PAYMENT_FAILURE_RATE=0.20` to support failure detection and chaos-style testing.

Fix applied:

No fix required. This is intentional behavior for SRE validation.

Preventive action:

Set `PAYMENT_FAILURE_RATE=0` for stable demos or increase it for chaos experiments.

## 2026-05-05 - Local Runtime Blocked By Docker Desktop

Severity: low

Root cause:

`docker compose up --build -d` failed because Docker Desktop's Linux engine pipe was unavailable.

Fix applied:

- Verified Compose syntax with `docker compose config`.
- Documented Docker Desktop startup requirement in `README.md`.

Preventive action:

Start Docker Desktop before running the stack.

## 2026-05-05 - Broken Virtual Environment

Severity: low

Root cause:

The checked-in local `.venv` points to a Python executable path that no longer exists.

Fix applied:

- Installed dependencies into the current user Python environment for validation.

Preventive action:

Delete and recreate `.venv` with `py -3.13 -m venv .venv` when local Python isolation is needed.

## 2026-05-05 - Payment Table Missing After Startup

Severity: high

Root cause:

Payment Service attempted database initialization before PostgreSQL was fully ready. The startup error was logged to Loki but not visible in container logs, and later payment writes failed because the `payments` table did not exist.

Fix applied:

- Added retryable database initialization during Payment Service startup.
- Added defensive `init_db()` before each payment insert.
- Restarted Payment Service.
- Verified checkout flow succeeds through API Gateway -> Order Service -> Payment Service -> PostgreSQL.

Preventive action:

- Add Docker Compose healthchecks and `depends_on` health conditions for PostgreSQL.
- Add tests that verify Payment Service creates the `payments` table.
- Surface DB initialization failures clearly in application logs.

## 2026-05-05 - Litmus API Gateway Pod Delete

Severity: medium

Root cause:

Intentional Litmus `pod-delete` chaos experiment targeted the API Gateway deployment with label `app=api-gateway`.

Impact:

The original API Gateway pod was deleted and replaced by Kubernetes. The service recovered and `/health` returned healthy.

Fix applied:

No manual fix required. Kubernetes Deployment controller recreated the pod. Litmus ChaosResult verdict was `Pass`.

Preventive action:

- Keep liveness and readiness probes enabled.
- Use more than one API Gateway replica outside low-memory local development.
- Continue validating Prometheus and Loki signals during each chaos run.

## 2026-05-05 - Full Local Chaos Matrix Run

Severity: high

Scope:

Executed or attempted the required local chaos scenarios against Docker Desktop Kubernetes.

Results:

| Scenario | Target | Mechanism | Result |
| --- | --- | --- | --- |
| Pod delete | API Gateway | Litmus `pod-delete` | Pass |
| Pod delete | Payment Service | Litmus `pod-delete` | Pass |
| Crash loop | Payment Service | Kubernetes command patch, then manifest restore | Verified and restored |
| CPU stress | Payment Service | Litmus `pod-cpu-hog-exec` | Pass |
| Memory stress | Payment Service | Litmus `pod-memory-hog-exec` | Pass |
| HTTP 503 | Payment Service | `PAYMENT_FAILURE_RATE=1` rollout | Verified 503s and restored |
| Dependency failure | Payment Service pod disruption | Litmus `pod-delete` | Pass |
| Network latency | Payment Service | Litmus `pod-network-latency` | Error: Docker Desktop CRI/container runtime limitation |
| Packet loss | Payment Service | Litmus `pod-network-loss` | Error: Docker Desktop CRI/container runtime limitation |
| Database down | Postgres | Litmus `pod-delete` | Pass |
| Slow database query | Postgres | Kubernetes Job with `pg_sleep(10)` | Completed |
| Node resource exhaustion | docker-desktop node | Litmus `node-cpu-hog` | Pass |
| Node memory pressure | docker-desktop node | Litmus `node-memory-hog` | Error/stuck helper; cleaned up |
| Container kill | Payment Service | Litmus `container-kill` | Error: Docker Desktop runtime injection limitation |

Root cause:

Most application-level and pod-level scenarios recovered correctly. Failed Litmus network/container-kill/node-memory scenarios were caused by local Docker Desktop Kubernetes limitations, mainly incompatible container runtime inspection for helper pods and constrained node memory.

Fix applied:

- Restored Payment Service after HTTP 503 and CrashLoopBackOff experiments.
- Cleaned up stuck node-memory-hog engine/runner/helper pods.
- Verified API Gateway and Prometheus health after experiments.

Preventive action:

- Re-run network and container-kill experiments on kind/minikube/cloud Kubernetes with a Litmus-compatible runtime socket configuration.
- Keep node memory tests bounded or run them on a cluster with more worker memory.
- Add dashboard annotations for chaos experiment start/end events.
- Keep all RCA entries in this file after each chaos run.

## 2026-05-05 - Multi-Node Kind Chaos Matrix Run

Severity: high

Cluster:

- Context: `kind-ai-sre-multinode`
- Nodes: `ai-sre-multinode-control-plane`, `ai-sre-multinode-worker`
- Runtime: containerd
- Gateway URL: `http://127.0.0.1:31080`
- Prometheus URL: `http://127.0.0.1:31090`
- Grafana URL: `http://127.0.0.1:31300`

Results:

| Scenario | Target | Result |
| --- | --- | --- |
| API Gateway pod delete | `api-gateway` | Pass |
| Payment pod delete / dependency failure | `payment-service` | Pass |
| Payment CPU hog | `payment-service` | Pass |
| Payment memory hog | `payment-service` | Pass |
| Payment container kill | `payment-service` | Pass |
| Postgres pod delete / DB down | `postgres` | Pass |
| Node CPU hog | `ai-sre-multinode-worker` | Pass |
| HTTP 503 injection | `payment-service` | Verified and restored |
| DB slow query | `postgres` | Completed |
| CrashLoopBackOff | `payment-service` | Verified and restored |
| Payment network latency | `payment-service` | Error: Litmus helper injection failure |
| Payment network packet loss | `payment-service` | Error: Litmus helper injection failure |
| Node memory hog | `ai-sre-multinode-worker` | Error: Litmus helper generic error |

Root cause:

The multi-node kind runtime successfully supports pod delete, CPU/memory pod stress, container kill, DB pod disruption, and node CPU stress. Network latency/loss and node-memory-hog still fail in Litmus helper pods under this local Docker Desktop + kind environment.

Fix applied:

- Restored Payment Service after HTTP 503 and CrashLoopBackOff experiments.
- Verified API Gateway health after every chaos scenario.
- Verified Prometheus health and application pods after the matrix.

Preventive action:

- Tune Litmus network fault runtime settings or run network faults on a cloud or VM-based Kubernetes cluster if kind helper limitations persist.
- Reduce node-memory-hog parameters further or move node memory pressure testing to a cluster with more memory.
- Keep multi-node kind as the default local cluster for future phases.

## 2026-05-06 — 10-Gap Remediation Session

Severity: medium

Root cause:

Full gap analysis against master prompt requirements identified 10 missing or broken items:
1. Loki query used wrong job label (`fastapi-app`) → agent got empty logs.
2. Dead `openai` import in agent.py added unnecessary overhead.
3. No Postgres healthcheck → payment-service could start before DB was ready.
4. Deprecated `@app.on_event("startup")` in payment_service.py.
5. No Loki NodePort on KinD → agent couldn't read logs from cluster.
6. Grafana had zero auto-provisioned datasources or dashboards.
7. No RCA server endpoint (Phase 10 requirement unmet).
8. No CI/CD pipeline (Phase 9 requirement unmet).
9. No service tests (noted as pending task).
10. Network chaos manifests missing `CONTAINER_RUNTIME=containerd`.

Fix applied:

- Fixed Loki query to `{job=~"api_gateway|order_service|payment_service|user_service"}`.
- Removed dead openai import and cp1252 encoding workaround.
- Added postgres healthcheck + `condition: service_healthy` in docker-compose.
- Replaced `on_event` with `lifespan` asynccontextmanager in payment_service.
- Updated `common.py` to accept optional `lifespan` parameter.
- Added Loki NodePort service (30100) and KinD port mapping (30100→31100).
- Created full Grafana provisioning: datasources + SRE dashboard (uid: sre-main).
- Created `ai_agent/rca_server.py` with /rca, /rca/summary, /rca/incidents, /rca/html.
- Created `.github/workflows/ci.yml` — 7-step CI/CD with smoke test.
- Created `tests/test_services.py` with 17 test cases and `tests/conftest.py`.
- Fixed network chaos YAMLs with `CONTAINER_RUNTIME=containerd` + `SOCKET_PATH`.
- Updated all 6 ai-context memory files.

Preventive action:

- Run `pytest tests/ -v` after every code change.
- CI pipeline blocks merges on test failure.
- Always verify Loki job label when adding new services.
- Always use `lifespan` not `on_event` for FastAPI startup hooks.

