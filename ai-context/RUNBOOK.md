# Runbook

Last updated: 2026-05-06

## Run Tests

```powershell
# Install test deps first
pip install -r requirements.txt

# Run all tests with coverage
pytest tests/ -v --cov=app --cov-report=term-missing
```

## Run RCA Server (Phase 10)

```powershell
cd ai_agent
uvicorn rca_server:rca_app --host 0.0.0.0 --port 8080
```

Endpoints:
- `http://localhost:8080/rca` — JSON list of all AI decisions
- `http://localhost:8080/rca/summary` — severity/action stats
- `http://localhost:8080/rca/html` — dark-themed HTML report

## CI/CD (Phase 9)

Pipeline runs automatically on push to `main` or `master`.
See `.github/workflows/ci.yml` for full steps.

To run locally before pushing:

```powershell
python -m compileall app ai_agent -q
pytest tests/ -v
docker compose config --quiet
docker build -t aisrechaossystem-web:local .
```



```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate
python -m pip install -r requirements.txt
```

## Run With Docker Compose

```powershell
docker compose up --build
```

## Service URLs

| Service | URL |
| --- | --- |
| API Gateway | `http://127.0.0.1:8000` |
| User Service | `http://127.0.0.1:8001` |
| Order Service | `http://127.0.0.1:8002` |
| Payment Service | `http://127.0.0.1:8003` |
| Prometheus | `http://127.0.0.1:9090` |
| Grafana | `http://127.0.0.1:3000` |
| Loki API | `http://127.0.0.1:3100` |
| PostgreSQL | `127.0.0.1:5432` |

## Smoke Test

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/checkout" -ContentType "application/json" -Body '{"user_id":1,"item":"book","amount":19.99}'
```

Expected result:

- Most calls return a paid order.
- Some calls may return HTTP 503 because `PAYMENT_FAILURE_RATE=0.20` intentionally injects payment failures.

## Metrics Checks

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/metrics" -UseBasicParsing
Invoke-WebRequest -Uri "http://127.0.0.1:8003/metrics" -UseBasicParsing
```

Prometheus example queries:

```text
api_gateway_request_count_total
payment_service_request_count_total
payment_service_request_latency_seconds_count
```

## AI Agent Dry Run

```powershell
cd ai_agent
$env:DRY_RUN="true"
$env:PROMETHEUS_URL="http://localhost:30090"
$env:LOKI_URL="http://localhost:30100"
python agent.py
```

## Debug Commands

```powershell
docker compose ps
docker compose logs api-gateway
docker compose logs payment-service
docker compose logs postgres
```

## Kubernetes Note

Kubernetes manifests now deploy the microservices architecture.

## Deploy To Docker Desktop Kubernetes

```powershell
.\k8s\deploy.bat
```

Manual deploy:

```powershell
docker build -t aisrechaossystem-web:latest .
kubectl apply -f k8s\namespace.yaml
kubectl apply -f k8s\pvc.yaml
kubectl apply -f k8s\configmap-prometheus.yaml
kubectl apply -f k8s\deployment-loki.yaml
kubectl apply -f k8s\deployment-fastapi.yaml
kubectl apply -f k8s\deployment-prometheus.yaml
kubectl apply -f k8s\deployment-grafana.yaml
```

Verify:

```powershell
kubectl get pods -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:30080/health"
```

## Deploy To Multi-Node Kind

```powershell
.\k8s\deploy-kind.ps1
```

Access:

```text
API Gateway: http://127.0.0.1:31080
Prometheus:  http://127.0.0.1:31090/graph
Grafana:     http://127.0.0.1:31300 admin/admin
```

Verify:

```powershell
kubectl config use-context kind-ai-sre-multinode
kubectl get nodes -o wide
kubectl get pods -n ai-sre-chaos -o wide
Invoke-RestMethod -Uri "http://127.0.0.1:31080/health"
Invoke-RestMethod -Uri "http://127.0.0.1:31090/-/healthy"
```

## Multi-Node Kind Litmus Matrix

Install Litmus:

```powershell
.\chaos\install-litmus-kind.ps1
```

Run matrix:

```powershell
.\chaos\run-kind-chaos-matrix.ps1
```

Known local result notes:

- Passed on kind: pod delete, payment CPU hog, payment memory hog, payment container kill, Postgres pod delete, node CPU hog.
- Verified on kind: HTTP 503 injection, DB slow query, CrashLoopBackOff and restore.
- Needs follow-up: network latency/loss helper errors and node-memory-hog helper error.

## Litmus Pod Delete

Install:

```powershell
.\chaos\install-litmus.ps1
```

Run:

```powershell
.\chaos\run-pod-delete.ps1
kubectl get chaosresults -n ai-sre-chaos
kubectl describe chaosengine api-gateway-pod-delete -n ai-sre-chaos
```

Validate recovery:

```powershell
kubectl rollout status deployment/api-gateway -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:30080/health"
```

## Staged Payment Chaos

```powershell
.\chaos\run-payment-cpu-hog.ps1
.\chaos\run-payment-memory-hog.ps1
.\chaos\run-payment-network-latency.ps1
.\chaos\run-payment-network-loss.ps1
```

Run one at a time. After each run:

```powershell
kubectl get chaosresults -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:30080/health"
```

## Service-Level HTTP 503 Experiment

```powershell
kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=1 -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:30080/checkout" -ContentType "application/json" -Body '{"user_id":1,"item":"http-503-test","amount":9.99}'
kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=0.20 -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos
```

## CrashLoopBackOff Experiment

```powershell
kubectl patch deployment payment-service -n ai-sre-chaos --type json --patch-file chaos\payment-crashloop-patch.json
kubectl get pods -n ai-sre-chaos -l app=payment-service
kubectl apply -f k8s\deployment-fastapi.yaml
kubectl rollout status deployment/payment-service -n ai-sre-chaos
```

## Database Slow Query

```powershell
kubectl delete job db-slow-query -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos\db-slow-query-job.yaml
kubectl wait --for=condition=complete job/db-slow-query -n ai-sre-chaos --timeout=60s
kubectl logs job/db-slow-query -n ai-sre-chaos
```

## Chaos Result Summary

```powershell
$r = kubectl get chaosresults -n ai-sre-chaos -o json | ConvertFrom-Json
$r.items | ForEach-Object {
  [PSCustomObject]@{
    Name=$_.metadata.name
    Verdict=$_.status.experimentStatus.verdict
    Phase=$_.status.experimentStatus.phase
    ErrorCode=$_.status.experimentStatus.errorOutput.errorCode
  }
} | Format-Table -AutoSize
```
