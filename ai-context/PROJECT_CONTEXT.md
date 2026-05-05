# Project Context

Last updated: 2026-05-06

## Current Progress

All 10 phases are in progress. Phases 1–8 are complete. Phase 9 (CI/CD) and Phase 10 (RCA dashboard) have been implemented.

## Features Implemented

- API Gateway service in `app/gateway.py`
- User Service in `app/user_service.py`
- Order Service in `app/order_service.py`
- Failure-prone Payment Service in `app/payment_service.py`
- Shared FastAPI telemetry helpers in `app/common.py` (supports lifespan parameter)
- PostgreSQL configured in `docker-compose.yml` with healthcheck
- Prometheus scrape config for all four services
- Backward-compatible `app/main.py` entrypoint that loads the gateway
- AI agent updated to consume strict JSON decisions, enforce confidence checks, support dry-run mode, log actions, and verify recovery
- **Loki query fixed** — agent now queries `{job=~"api_gateway|..."}` instead of the wrong `job="fastapi-app"`
- **Dead openai import removed** from agent.py
- Kubernetes deployment for Postgres and all four microservices
- Litmus pod-delete chaos pack under `chaos/`
- Staged Litmus payment-service chaos manifests for CPU, memory, latency, and packet loss
- **Network chaos manifests fixed** with `CONTAINER_RUNTIME=containerd` + `SOCKET_PATH`
- Loki NodePort service (port 30100) added to `k8s/deployment-loki.yaml`
- KinD port mapping for Loki (30100→31100) added to `k8s/kind-multinode.yaml`
- **Grafana auto-provisioning** — datasources (Prometheus + Loki) and SRE dashboard load automatically
- **RCA server** in `ai_agent/rca_server.py` — REST + HTML report endpoint
- **CI/CD pipeline** in `.github/workflows/ci.yml` — lint, test, build, smoke test
- **Service tests** in `tests/test_services.py` — 17 test cases across all 4 services
- **Payment Service** updated to use modern FastAPI `lifespan` pattern

## Pending Tasks

- Re-run network latency/loss chaos experiments with containerd fix on kind.
- Tune node-memory-hog parameters further or test on VM-based cluster.
- Add Grafana dashboard annotations for chaos experiment start/end events.
- Add GitHub Container Registry (GHCR) push step to CI after secrets are configured.

## Known Issues

- Payment Service uses a configurable random failure rate and will intentionally return HTTP 503 sometimes.
- The AI agent is in dry-run mode by default (`DRY_RUN=true`).
- Network latency/loss chaos previously failed due to missing `CONTAINER_RUNTIME=containerd` — now fixed in YAML.
- Node-memory-hog still returns helper errors on kind; tuning in progress.

## Decisions Taken

- Keep one Docker image and run different service modules through different Compose commands.
- Use PostgreSQL for payment persistence.
- Keep user and order data in memory for Phase 1 simplicity.
- Default `DRY_RUN=true` for autonomous healing.
- Use namespaced Prometheus metrics per service to avoid metric collisions.
- Keep Payment Service failure injection enabled in local Compose.
- Use `imagePullPolicy: Never` for local Docker Desktop Kubernetes.
- Use `lifespan` context manager pattern (not deprecated `on_event`).
- Use raw HTTP requests to OpenRouter — do not use openai SDK.
- Grafana provisioned via files — no manual datasource setup required.
