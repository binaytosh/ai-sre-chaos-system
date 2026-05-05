@echo off
REM Kubernetes deployment script for AI SRE Chaos System microservices

echo === AI SRE Chaos System: Kubernetes Deployment ===
echo.

cd ..

where kubectl >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo kubectl not found. Install kubectl first.
    exit /b 1
)

where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo docker not found. Install Docker Desktop first.
    exit /b 1
)

echo Checking Kubernetes cluster...
kubectl cluster-info >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Cannot connect to Kubernetes. Enable Kubernetes in Docker Desktop or start your cluster.
    exit /b 1
)

echo Building application image...
docker build -t aisrechaossystem-web:latest .
if %ERRORLEVEL% NEQ 0 (
    echo Docker build failed.
    exit /b 1
)

echo Applying manifests...
kubectl delete deployment fastapi-app service fastapi-app configmap fastapi-app-code -n ai-sre-chaos --ignore-not-found
kubectl apply -f k8s\namespace.yaml
kubectl apply -f k8s\pvc.yaml
kubectl apply -f k8s\configmap-prometheus.yaml
kubectl apply -f k8s\deployment-loki.yaml
kubectl apply -f k8s\deployment-fastapi.yaml
kubectl apply -f k8s\deployment-prometheus.yaml
kubectl apply -f k8s\deployment-grafana.yaml

echo Waiting for workloads...
kubectl rollout status deployment/postgres -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/user-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/payment-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/order-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/api-gateway -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/prometheus -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/grafana -n ai-sre-chaos --timeout=180s

echo.
echo Pods:
kubectl get pods -n ai-sre-chaos
echo.
echo Services:
kubectl get svc -n ai-sre-chaos
echo.
echo Access:
echo   API Gateway: http://localhost:30080
echo   Prometheus:  http://localhost:30090/graph
echo   Grafana:     http://localhost:30300 admin/admin
