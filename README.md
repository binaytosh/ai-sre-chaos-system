# 🚀 AI SRE Chaos System — Complete Documentation

**Author:** Binaytosh  
**GitHub:** [github.com/binaytosh/ai-sre-chaos-system](https://github.com/binaytosh/ai-sre-chaos-system)  
**Last Updated:** 2026-05-06

---

## 📌 What Is This System?

This is a **production-grade, self-healing SRE (Site Reliability Engineering) system** built from scratch.

It simulates a real-world e-commerce backend made of **4 microservices**, with:
- Full **monitoring** (metrics + logs)
- An **AI agent** that detects failures and automatically fixes them
- **Chaos engineering** to intentionally break things and test recovery
- A **CI/CD pipeline** that validates every code change automatically

> **In simple terms:** The system breaks itself on purpose, detects the problem using AI, fixes it automatically, and proves it recovered — all without human intervention.

---

## 🏗️ System Architecture

```
                          ┌─────────────────────┐
     HTTP Request ──────► │    API Gateway       │  :8000 / :30080
                          │  (FastAPI)           │
                          └────────┬────────────┘
                                   │
                    ┌──────────────▼──────────────┐
                    │       Order Service          │  :8002
                    │  - Validates user            │
                    │  - Creates order             │
                    └──────┬──────────────┬───────┘
                           │              │
               ┌───────────▼──┐    ┌──────▼──────────┐
               │ User Service │    │ Payment Service  │  :8003
               │  :8001       │    │ (failure-prone)  │
               └──────────────┘    └───────┬──────────┘
                                           │
                                    ┌──────▼──────┐
                                    │  PostgreSQL  │  :5432
                                    │  (payments)  │
                                    └─────────────┘

  OBSERVABILITY:  Prometheus :9090  │  Loki :3100  │  Grafana :3000
  AI LAYER:       agent.py — reads metrics+logs → LLM → kubectl fix
  RCA LAYER:      rca_server.py — GET /rca /rca/summary /rca/html
```

---

## 📂 Project Structure

```
AI SRE CHAOS System/
├── app/                        ← 4 microservice Python files
│   ├── common.py               ← Shared telemetry (Prometheus + Loki)
│   ├── gateway.py              ← API Gateway
│   ├── user_service.py         ← User Service
│   ├── order_service.py        ← Order Service
│   └── payment_service.py      ← Payment Service (PostgreSQL-backed)
├── ai_agent/                   ← AI healing brain
│   ├── agent.py                ← Autonomous healing loop
│   └── rca_server.py           ← RCA REST + HTML report server
├── k8s/                        ← Kubernetes manifests
├── chaos/                      ← Litmus Chaos experiments
├── grafana-provisioning/       ← Auto-provisioned datasources + dashboard
├── tests/                      ← 16 automated service tests
├── ai-context/                 ← Persistent AI memory (6 files)
├── .github/workflows/ci.yml    ← CI/CD pipeline
├── docker-compose.yml          ← Local Docker stack (9 containers)
└── Dockerfile                  ← Single image for all 4 services
```

---

## ✅ Prerequisites

| Tool | Why Needed |
|---|---|
| **Docker Desktop** | Runs all services in containers |
| **Python 3.13** | Run services locally / AI agent |
| **kubectl** | Manage Kubernetes (comes with Docker Desktop) |
| **KinD** | Local multi-node Kubernetes (in `.tools/kind.exe`) |
| **Git** | Version control |

---

# 🚦 SETUP — Step by Step

## STEP 1 — Clone the Repository

```powershell
git clone https://github.com/binaytosh/ai-sre-chaos-system.git
cd "ai-sre-chaos-system"
```
**Why:** Gets all the code onto your machine from GitHub.

---

## STEP 2 — Add Your OpenRouter API Key

```powershell
New-Item -Path "ai_agent\.env" -ItemType File -Force
Add-Content "ai_agent\.env" "OPENAI_API_KEY=your-openrouter-key-here"
```
Get a free key at: [openrouter.ai](https://openrouter.ai)

**Why:** The AI agent sends Prometheus metrics + Loki logs to an LLM for analysis. Without this, AI step is skipped (everything else still works).

---

## STEP 3 — Install Python Dependencies

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate
pip install -r requirements.txt
```
**Why:** Installs FastAPI, Prometheus client, psycopg, pytest, etc. in an isolated environment.

---

## STEP 4 — Run Tests (Verify Code Is Correct)

```powershell
pytest tests/ -v --cov=app --cov-report=term-missing
```
**Expected:** 16 tests pass across all 4 services.

**Why:** Validates every service before running anything. Tests check health endpoints, blocked user rejection (403), validation errors (422), and end-to-end order flow.

---

# 🐳 DOCKER COMPOSE (LOCAL DEV)

## STEP 5 — Start the Full Stack

```powershell
docker compose up --build
```

Starts **9 containers**:

| Container | Port | Role |
|---|---|---|
| `api-gateway` | 8000 | Public entry point |
| `user-service` | 8001 | User profiles |
| `order-service` | 8002 | Order creation |
| `payment-service` | 8003 | Payments (DB-backed) |
| `postgres` | 5432 | Payment storage |
| `prometheus` | 9090 | Metrics collection |
| `loki` | 3100 | Log storage |
| `promtail` | — | Log shipper |
| `grafana` | 3000 | Dashboards |

**Why:** One command starts everything. Services communicate via Docker internal DNS (`http://order-service:8000`). PostgreSQL has a healthcheck so payment-service waits until DB is ready.

---

## STEP 6 — Test the Checkout Flow

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:8000/checkout" `
  -ContentType "application/json" `
  -Body '{"user_id": 1, "item": "laptop", "amount": 999.99}'
```

**Full flow:**
1. API Gateway → Order Service (`POST /orders`)
2. Order Service → User Service (`GET /users/1`) → validates user is **active**
3. Order Service → Payment Service (`POST /payments`)
4. Payment Service → PostgreSQL (writes record)
5. Response returns back through the chain

> ⚠️ ~20% of calls return 503 intentionally (`PAYMENT_FAILURE_RATE=0.20`). This simulates real-world payment gateway failures.

---

## STEP 7 — View Prometheus Metrics

Open: [http://localhost:9090](http://localhost:9090)

```
# Example queries:
api_gateway_request_count_total
rate(payment_service_request_count_total{http_status="503"}[1m])
histogram_quantile(0.99, rate(payment_service_request_latency_seconds_bucket[1m]))
```
**Why:** Prometheus scrapes `/metrics` from all 4 services every 15s — giving us request count, error rate, and latency.

---

## STEP 8 — View Grafana Dashboard

Open: [http://localhost:3000](http://localhost:3000) → admin / admin

The **"AI SRE — Service Health"** dashboard loads automatically (no manual setup).

Panels: Service health stats | Request rate | Error rate | P99 latency | Payment failures | Live error logs

**Why:** `grafana-provisioning/` folder auto-wires Prometheus + Loki datasources and the dashboard on first startup.

---

# ☸️ KUBERNETES (KIND CLUSTER)

## STEP 9 — Create Cluster

```powershell
.\.tools\kind.exe create cluster --config k8s\kind-multinode.yaml
```
Creates 1 control-plane + 1 worker node inside Docker.

**Why:** Needed to test real Kubernetes features: pod auto-restart, chaos experiments, scaling, PVCs.

## STEP 10 — Deploy to Kubernetes

```powershell
.\k8s\deploy-kind.ps1
```

Or manually:
```powershell
kubectl apply -f k8s\namespace.yaml        # Namespace isolation
kubectl apply -f k8s\pvc.yaml              # Persistent storage
kubectl apply -f k8s\configmap-prometheus.yaml
kubectl apply -f k8s\deployment-loki.yaml
kubectl apply -f k8s\deployment-fastapi.yaml   # All 4 services + Postgres
kubectl apply -f k8s\deployment-prometheus.yaml
kubectl apply -f k8s\deployment-grafana.yaml
```

**Verify:**
```powershell
kubectl get pods -n ai-sre-chaos
Invoke-RestMethod -Uri "http://localhost:31080/health"
```

---

# 💥 CHAOS ENGINEERING (LITMUS)

## STEP 11 — Install Litmus Operator

```powershell
.\chaos\install-litmus-kind.ps1
```
**Why:** Litmus watches for `ChaosEngine` resources and runs experiments. Think of it as a "fire drill controller" for Kubernetes.

## STEP 12 — Run Experiments

| Experiment | Command | What It Tests |
|---|---|---|
| Pod Delete | `kubectl apply -f chaos\payment-pod-delete.yaml` | K8s auto-restart |
| CPU Hog | `kubectl apply -f chaos\payment-cpu-hog.yaml` | CPU pressure resilience |
| Memory Hog | `kubectl apply -f chaos\payment-memory-hog.yaml` | OOM resilience |
| Network Latency | `kubectl apply -f chaos\payment-network-latency.yaml` | Timeout handling |
| HTTP 503 Flood | `kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=1 -n ai-sre-chaos` | Downstream failure |
| DB Disruption | `kubectl apply -f chaos\postgres-pod-delete.yaml` | Data persistence |
| CrashLoop | `kubectl patch deployment payment-service -n ai-sre-chaos --type json --patch-file chaos\payment-crashloop-patch.json` | Bad deploy recovery |

**Check results:**
```powershell
kubectl get chaosresults -n ai-sre-chaos
```

---

# 🤖 AI AGENT (AUTO-HEALING)

## STEP 13 — Run the AI Agent

```powershell
cd ai_agent
$env:DRY_RUN = "true"          # Safe mode — logs actions without executing
$env:PROMETHEUS_URL = "http://localhost:31090"
$env:LOKI_URL = "http://localhost:31100"
python agent.py
```

**Agent loop (every 60 seconds):**
```
Fetch metrics from Prometheus
Fetch logs from Loki
Send to LLM (OpenRouter) for analysis
Receive JSON decision:
  {issue, root_cause, severity, action_type, command, confidence}
If confidence > 80 AND command is allowed AND NOT dry-run:
  Execute kubectl command
  Verify /health endpoint
  Log result to ai_agent_actions.log
```

**Safety guards:**
- Confidence must be > 80 to execute
- Only 3 allowed commands: `rollout restart`, `scale`, `delete pod`
- Must include `-n ai-sre-chaos` namespace
- Default: `DRY_RUN=true`

---

# 📊 RCA SERVER (PHASE 10)

## STEP 14 — Start RCA Server

```powershell
cd ai_agent
uvicorn rca_server:rca_app --host 0.0.0.0 --port 8080
```

| URL | Returns |
|---|---|
| http://localhost:8080/rca | All AI decisions as JSON |
| http://localhost:8080/rca/summary | Severity/action stats |
| http://localhost:8080/rca/incidents | INCIDENTS.md content |
| http://localhost:8080/rca/html | **Shareable dark-themed HTML report** |

---

# 🔄 CI/CD PIPELINE

Every push to `main` triggers GitHub Actions automatically:

```
Push → Syntax Check → Tests → Docker Compose Validate → Docker Build → Smoke Test → Upload Coverage
```

**View:** [github.com/binaytosh/ai-sre-chaos-system/actions](https://github.com/binaytosh/ai-sre-chaos-system/actions)

CI passed on first push in **41 seconds** ✅

---

# 🐛 QUICK TROUBLESHOOTING

```powershell
# Service logs
docker compose logs payment-service
kubectl logs -l app=payment-service -n ai-sre-chaos

# Payment always 503?
kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=0.20 -n ai-sre-chaos

# Pod crashing?
kubectl describe pod <name> -n ai-sre-chaos

# KinD cluster missing?
.\.tools\kind.exe get clusters
kubectl config use-context kind-ai-sre-multinode
```

---

# 📊 All 10 Phases — Status

| Phase | Description | Status |
|---|---|---|
| 1 | Microservices (Gateway, User, Order, Payment) | ✅ Done |
| 2 | Dockerization | ✅ Done |
| 3 | Monitoring (Prometheus + Grafana) | ✅ Done |
| 4 | Logging (Loki + Promtail) | ✅ Done |
| 5 | Kubernetes deployment | ✅ Done |
| 6 | AI Agent (OpenRouter LLM) | ✅ Done |
| 7 | Execution Engine (auto-healing) | ✅ Done |
| 8 | Litmus Chaos (10+ scenarios) | ✅ Done |
| 9 | CI/CD Pipeline (GitHub Actions) | ✅ Done |
| 10 | RCA Dashboard + Memory System | ✅ Done |

---

*Documentation — AI SRE Chaos System — 2026-05-06*
