# AI SRE Chaos System

## Current Status

The project now has the required Phase 1 microservices foundation:

- API Gateway: `app/gateway.py`
- User Service: `app/user_service.py`
- Order Service: `app/order_service.py`
- Payment Service: `app/payment_service.py`
- PostgreSQL database for payments
- Shared Prometheus and Loki telemetry helpers
- Persistent AI memory in `ai-context/`

Service flow:

```text
User -> API Gateway -> Order Service -> Payment Service -> PostgreSQL
                         |
                         -> User Service
```

## Phase 1: Microservices Setup

### Concept
Build a small FastAPI microservices system. This is the foundation for monitoring, AI analysis, self-healing, and chaos testing.

### Why it matters
Chaos and auto-healing are only useful when failures happen across real service boundaries. Splitting the app lets us detect payment failures, dependency failures, latency, logs, and service health independently.

### Implementation
Files:

- `app/common.py`
- `app/gateway.py`
- `app/user_service.py`
- `app/order_service.py`
- `app/payment_service.py`
- `requirements.txt`
- `docker-compose.yml`
- `prometheus.yml`
- `ai-context/*`

### Recommended Python version
Use Python 3.13 or 3.12. Python 3.14 may trigger package build issues on Windows.

### How to run
1. Open terminal in this folder.
2. Create a Python virtual environment with Python 3.13:

```powershell
py -3.13 -m venv .venv
```

3. Activate the environment:

```powershell
.\.venv\Scripts\Activate
```

4. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

5. Start the full local stack with Docker Desktop running:

```powershell
docker compose up --build
```

### Service URLs

| Service | URL |
|---------|-----|
| API Gateway | `http://127.0.0.1:8000` |
| User Service | `http://127.0.0.1:8001` |
| Order Service | `http://127.0.0.1:8002` |
| Payment Service | `http://127.0.0.1:8003` |
| Prometheus | `http://127.0.0.1:9090` |
| Grafana | `http://127.0.0.1:3000` |

### Smoke test

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/checkout" -ContentType "application/json" -Body '{"user_id":1,"item":"book","amount":19.99}'
```

Expected output:

```json
{
  "id": "generated-order-id",
  "user_id": 1,
  "item": "book",
  "amount": 19.99,
  "payment_id": "generated-payment-id",
  "status": "paid",
  "created_at": "timestamp"
}
```

Note: the Payment Service intentionally has `PAYMENT_FAILURE_RATE=0.20`, so some checkout calls return HTTP 503. Set `PAYMENT_FAILURE_RATE=0` in `docker-compose.yml` for stable demos.

### Troubleshooting
If installation fails with SSL certificate errors, try:

```powershell
python -m pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

If Docker fails with `dockerDesktopLinuxEngine` pipe errors, start Docker Desktop and wait until the engine is running, then retry:

```powershell
docker compose up --build
```

### What should happen

- API Gateway starts on port `8000`.
- User Service starts on port `8001`.
- Order Service starts on port `8002`.
- Payment Service starts on port `8003`.
- PostgreSQL starts on port `5432`.
- Prometheus scrapes all services.
- Grafana is available with admin/admin.

### Small tasks for you
1. Run the smoke test several times and observe payment failures.
2. Open Prometheus and query `payment_service_request_count_total`.
3. Set `PAYMENT_LATENCY_MS=1000` and watch request latency increase.

## Phase 2: Dockerize the app

### Concept
Package the FastAPI service into a Docker container so it can run consistently on any machine.

### Why it matters
Containers make deployment repeatable and isolate your app from host differences.

### Files added
- `Dockerfile`
- `docker-compose.yml`
- `.dockerignore`

### How to run
1. Make sure Docker Desktop is installed and running.
2. Build the Docker image:

```powershell
docker build -t ai-sre-chaos-phase2 .
```

3. Run the container:

```powershell
docker run -p 8000:8000 ai-sre-chaos-phase2
```

4. Or use Docker Compose for local development:

```powershell
docker compose up --build
```

### What should happen
- Docker should build the image successfully.
- The app should be available at `http://127.0.0.1:8000`.
- `GET /` should still return the same JSON.
- `docker compose up` should start the service and keep logs in the terminal.

### Small tasks for you
1. Change `CMD` in `Dockerfile` to use `--reload` for development and see the difference.
2. Add a second service to `docker-compose.yml` for a future AI worker.
3. Stop the container and rebuild after changing `app/main.py` to verify the new code runs.

## Phase 3: Add Prometheus monitoring

### Concept
Expose app metrics and run Prometheus to scrape them automatically.

### Why it matters
Prometheus gives you a live view of your app's behavior, so you can detect latency and request problems before users complain.

### Files changed
- `app/main.py`
- `requirements.txt`
- `docker-compose.yml`
- `prometheus.yml`

### How to run
1. Make sure Docker Desktop is running.
2. Rebuild and launch services:

```powershell
docker compose up --build
```

3. Open the app:

```text
http://127.0.0.1:8000/
```

4. View metrics directly:

```text
http://127.0.0.1:8000/metrics
```

5. Open Prometheus:

```text
http://127.0.0.1:9090
```

### What should happen
- App still responds at port `8000`
- Prometheus is available at `http://127.0.0.1:9090`
- `/metrics` returns Prometheus-formatted data
- Prometheus scrapes `web:8000` automatically every 15 seconds

### Small tasks for you
1. Open `http://127.0.0.1:8000/metrics` and look for `app_request_count`.
2. Generate some app requests, then in Prometheus query `app_request_latency_seconds_bucket`.
3. Add a custom metric like `app_health_status` in `app/main.py`.

## Phase 4: Add logging (Loki)

### Concept
Add structured logging to the app and run Loki to collect logs, with Grafana for visualization.

### Why it matters
Logs are the raw data for AI analysis. Loki aggregates logs so you can search and correlate them with metrics.

### Files changed
- `app/main.py`
- `docker-compose.yml`
- `prometheus.yml`

### How to run
1. Make sure Docker Desktop is running.
2. Rebuild and launch all services:

```powershell
docker compose up --build
```

3. Open the app:

```text
http://127.0.0.1:8000/
```

4. Open Grafana:

```text
http://127.0.0.1:3000
```

5. Login with `admin` / `admin`

### Troubleshooting
If you get TLS handshake timeout errors:
1. Open Docker Desktop → Settings → Resources → Proxies
2. Clear the HTTP and HTTPS proxy fields
3. Restart Docker Desktop
4. Try again: `docker compose up --build`

### What should happen
- App still responds at port `8000`
- Loki collects logs on port `3100` (API only, no web UI)
- Grafana is available at `http://127.0.0.1:3000`
- Prometheus scrapes both app and Loki

### How to view logs in Grafana
1. Open `http://127.0.0.1:3000` (admin/admin)
2. Go to Configuration → Data sources
3. Add Loki datasource:
   - URL: `http://loki:3100`
   - Save & Test
4. Create a new dashboard or explore logs:
   - Go to Explore
   - Select Loki datasource
   - Query: `{job="fastapi-app"}` to see app logs

### Quick test: Generate and view logs
```powershell
# Restart services to pick up code changes
docker compose down
docker compose up --build

# Generate some logs by hitting endpoints
Invoke-WebRequest -Uri "http://127.0.0.1:8000/" -UseBasicParsing
Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing
Invoke-WebRequest -Uri "http://127.0.0.1:8000/metrics" -UseBasicParsing

# Query Loki directly for logs
Invoke-WebRequest -Uri "http://127.0.0.1:3100/loki/api/v1/query?query={job=%22fastapi-app%22}&limit=10" -UseBasicParsing | Select-Object Content
```

### Alternative: Test Loki API directly
If Grafana setup is difficult, test Loki directly:
```powershell
# Generate logs by hitting the app
Invoke-WebRequest -Uri "http://127.0.0.1:8000/" -UseBasicParsing

# Query Loki for logs
Invoke-WebRequest -Uri "http://127.0.0.1:3100/loki/api/v1/query?query={job=%22fastapi-app%22}&limit=10" -UseBasicParsing | Select-Object Content
```

### Small tasks for you
1. Access the app endpoints and check logs in Grafana's Loki datasource.
2. Add a new endpoint that logs an error message.
3. Configure a Grafana dashboard to show app logs and metrics together.

## Phase 5: Kubernetes Deployment

### Concept
Move the entire stack from Docker Compose to Kubernetes for production-grade orchestration, auto-scaling, and self-healing.

### Why it matters
Kubernetes automatically restarts failed pods, scales services based on load, and manages storage/networking. This is how SRE systems run in the cloud.

### What's included
- Kubernetes Namespace for isolation
- Deployments for FastAPI, Prometheus, Loki, Grafana
- Services to expose the apps
- PersistentVolumeClaims for data storage
- ConfigMaps for Prometheus configuration

### Prerequisites
- Kubernetes cluster running (local: kind, minikube, or Docker Desktop K8s)
- `kubectl` installed and configured
- Docker image built

### How to deploy

#### Option 1: Windows PowerShell
```powershell
cd k8s
docker build -t aisrechaossystem-web:latest ..
kubectl apply -f namespace.yaml
kubectl apply -f pvc.yaml
kubectl apply -f configmap-prometheus.yaml
kubectl apply -f deployment-prometheus.yaml
kubectl apply -f deployment-loki.yaml
kubectl apply -f deployment-grafana.yaml
kubectl apply -f deployment-fastapi.yaml
```

#### Option 2: Automated Script
Windows:
```powershell
.\k8s\deploy.bat
```

Linux/Mac:
```bash
bash ./k8s/deploy.sh
```

### Verify Deployment
```powershell
# Check pod status
kubectl get pods -n ai-sre-chaos

# Check services
kubectl get svc -n ai-sre-chaos

# View logs
kubectl logs -n ai-sre-chaos -l app=fastapi-app
```

### Access Services

| Service | URL | Port |
|---------|-----|------|
| FastAPI App | `http://localhost:30080` | 30080 |
| Prometheus | `http://localhost:30090/graph` | 30090 |
| Grafana | `http://localhost:30300` | 30300 |

Grafana login: `admin` / `admin`

### Port Forwarding (alternative)
If NodePort doesn't work, use port-forward:

```powershell
# Grafana
kubectl port-forward -n ai-sre-chaos svc/grafana 3000:3000

# Prometheus
kubectl port-forward -n ai-sre-chaos svc/prometheus 9090:9090

# FastAPI
kubectl port-forward -n ai-sre-chaos svc/fastapi-app 8000:8000
```

Then access at `http://localhost:3000`, `http://localhost:9090`, `http://localhost:8000`

### Cleanup
```powershell
kubectl delete namespace ai-sre-chaos
```

### Small tasks for you
1. Deploy to your Kubernetes cluster using the script
2. Check pod logs: `kubectl logs -n ai-sre-chaos <pod-name>`
3. Scale the FastAPI app: `kubectl scale deployment -n ai-sre-chaos fastapi-app --replicas=3`
4. View resource usage: `kubectl top pods -n ai-sre-chaos`
