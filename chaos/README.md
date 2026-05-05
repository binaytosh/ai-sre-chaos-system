# Litmus Chaos Pack

Last updated: 2026-05-05

This folder contains the first Litmus experiment pack for the AI SRE Chaos System.

Official references used:

- Litmus operator install: `https://litmuschaos.github.io/litmus/litmus-operator-latest.yaml`
- Litmus pod-delete experiment docs: `https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-delete/`
- Litmus pod-cpu-hog-exec docs: `https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-cpu-hog-exec/`
- Litmus pod-memory-hog-exec docs: `https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-memory-hog-exec/`
- Litmus pod-network-latency docs: `https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-network-latency/`
- Litmus pod-network-loss docs: `https://litmuschaos.github.io/litmus/experiments/categories/pods/pod-network-loss/`

## Scenario 1: API Gateway Pod Delete

### Explanation

The pod-delete experiment deletes an application pod and validates whether Kubernetes recreates it and the service recovers. This is the first safe chaos test because it exercises deployment self-healing, readiness probes, Prometheus signals, logs, and the AI agent's restart/remediation reasoning.

### Litmus Setup

```powershell
kubectl create namespace litmus --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f https://litmuschaos.github.io/litmus/litmus-operator-latest.yaml
kubectl get pods -n litmus
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-delete/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-cpu-hog-exec/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-memory-hog-exec/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-network-latency/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-network-loss/fault.yaml
kubectl apply -f chaos/pod-delete-rbac.yaml
kubectl apply -f chaos/chaos-rbac.yaml
```

### Execute

```powershell
kubectl apply -f chaos/pod-delete-api-gateway.yaml
kubectl get pods -n ai-sre-chaos -w
```

### Expected Behavior

- Litmus creates a chaos-runner pod.
- One `api-gateway` pod is deleted.
- Kubernetes creates a replacement pod.
- `GET http://127.0.0.1:30080/health` returns healthy after recovery.

### Metrics Impact

Prometheus queries:

```text
api_gateway_request_count_total
api_gateway_request_latency_seconds_count
up{job="api-gateway"}
```

Expected signals:

- `up{job="api-gateway"}` can briefly drop or miss a scrape.
- API latency and error count may increase during pod replacement.

### Logs Impact

Useful commands:

```powershell
kubectl logs -n ai-sre-chaos -l app=api-gateway --tail=100
kubectl get events -n ai-sre-chaos --sort-by=.lastTimestamp
kubectl get chaosresults -n ai-sre-chaos
```

### AI Analysis

Expected AI JSON for a recovered pod delete:

```json
{
  "issue": "API gateway pod was deleted during chaos test and recovered",
  "root_cause": "Intentional Litmus pod-delete experiment",
  "severity": "medium",
  "recommended_fix": "No manual fix required if the deployment recovered and health checks pass",
  "action_type": "investigate",
  "command": "",
  "confidence": 75
}
```

Expected AI JSON if recovery fails:

```json
{
  "issue": "API gateway unavailable after pod-delete chaos",
  "root_cause": "Deployment did not recover or readiness probe continues failing",
  "severity": "critical",
  "recommended_fix": "Restart the API gateway deployment and verify health",
  "action_type": "restart",
  "command": "kubectl rollout restart deployment/api-gateway -n ai-sre-chaos",
  "confidence": 90
}
```

### Auto-Fix Execution

Dry-run mode:

```powershell
cd ai_agent
$env:DRY_RUN="true"
$env:PROMETHEUS_URL="http://localhost:30090"
$env:LOKI_URL="http://localhost:3100"
$env:HEALTH_URL="http://localhost:30080/health"
python agent.py
```

Live mode:

```powershell
cd ai_agent
$env:DRY_RUN="false"
$env:PROMETHEUS_URL="http://localhost:30090"
$env:LOKI_URL="http://localhost:3100"
$env:HEALTH_URL="http://localhost:30080/health"
python agent.py
```

### Recovery Validation

```powershell
kubectl rollout status deployment/api-gateway -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:30080/health"
```

### RCA Template

```text
Incident: API Gateway Pod Delete
Root cause: Intentional Litmus pod-delete experiment.
Impact: Temporary gateway pod interruption; service should recover through Deployment controller.
Fix applied: None if recovered automatically; otherwise restart deployment/api-gateway.
Preventive action: Keep readiness/liveness probes and at least two replicas in non-local environments.
```

## Staged Payment Service Chaos Scenarios

These are ready to run but were not executed automatically after creation.

| Scenario | Manifest | Run Script | Expected Signal |
| --- | --- | --- | --- |
| CPU stress | `chaos/payment-cpu-hog.yaml` | `.\chaos\run-payment-cpu-hog.ps1` | Higher payment latency and CPU saturation |
| Memory stress | `chaos/payment-memory-hog.yaml` | `.\chaos\run-payment-memory-hog.ps1` | Memory pressure, possible OOM/restart if limits are exceeded |
| Network latency | `chaos/payment-network-latency.yaml` | `.\chaos\run-payment-network-latency.ps1` | Checkout latency and possible payment timeouts |
| Packet loss | `chaos/payment-network-loss.yaml` | `.\chaos\run-payment-network-loss.ps1` | Intermittent payment failures and 503s |
| Payment pod delete | `chaos/payment-pod-delete.yaml` | `kubectl apply -f chaos/payment-pod-delete.yaml` | Dependency interruption and recovery |
| Payment container kill | `chaos/payment-container-kill.yaml` | `kubectl apply -f chaos/payment-container-kill.yaml` | Container restart or runtime injection error on Docker Desktop |
| Postgres pod delete | `chaos/postgres-pod-delete.yaml` | `kubectl apply -f chaos/postgres-pod-delete.yaml` | DB downtime and recovery |
| Node CPU hog | `chaos/node-cpu-hog.yaml` | `kubectl apply -f chaos/node-cpu-hog.yaml` | Bounded node CPU pressure |
| Node memory hog | `chaos/node-memory-hog.yaml` | `kubectl apply -f chaos/node-memory-hog.yaml` | Bounded node memory pressure |
| DB slow query | `chaos/db-slow-query-job.yaml` | `kubectl apply -f chaos/db-slow-query-job.yaml` | Slow database execution |
| Crash loop | `chaos/payment-crashloop-patch.json` | `kubectl patch deployment payment-service -n ai-sre-chaos --type json --patch-file chaos/payment-crashloop-patch.json` | Payment pod enters CrashLoopBackOff |

Validation pattern for each scenario:

```powershell
kubectl get chaosresults -n ai-sre-chaos
kubectl describe chaosengine <engine-name> -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:30080/health"
```

Prometheus queries:

```text
payment_service_request_count_total
payment_service_request_latency_seconds_count
up{job="payment-service"}
```

## Local Docker Desktop Notes

Observed results on 2026-05-05:

- Passed: API Gateway pod delete, Payment pod delete, Payment CPU hog, Payment memory hog, Postgres pod delete, Node CPU hog.
- Verified manually: HTTP 503 injection, DB slow query, Payment CrashLoopBackOff and restore.
- Docker Desktop runtime limitation: network latency, packet loss, and container-kill could not inspect the container namespace through the expected CRI API.
- Docker Desktop memory limitation: node-memory-hog helper stalled and was cleaned up.
