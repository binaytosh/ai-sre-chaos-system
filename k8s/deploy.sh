#!/bin/bash
set -euo pipefail

echo "=== AI SRE Chaos System: Kubernetes Deployment ==="
echo ""

cd ..

if ! command -v kubectl >/dev/null 2>&1; then
  echo "kubectl not found. Install kubectl first."
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "docker not found. Install Docker first."
  exit 1
fi

echo "Checking Kubernetes cluster..."
kubectl cluster-info >/dev/null

echo "Building application image..."
docker build -t aisrechaossystem-web:latest .

echo "Applying manifests..."
kubectl delete deployment fastapi-app service fastapi-app configmap fastapi-app-code -n ai-sre-chaos --ignore-not-found
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/pvc.yaml
kubectl apply -f k8s/configmap-prometheus.yaml
kubectl apply -f k8s/deployment-loki.yaml
kubectl apply -f k8s/deployment-fastapi.yaml
kubectl apply -f k8s/deployment-prometheus.yaml
kubectl apply -f k8s/deployment-grafana.yaml

echo "Waiting for workloads..."
kubectl rollout status deployment/postgres -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/user-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/payment-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/order-service -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/api-gateway -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/prometheus -n ai-sre-chaos --timeout=180s
kubectl rollout status deployment/grafana -n ai-sre-chaos --timeout=180s

echo ""
echo "Pods:"
kubectl get pods -n ai-sre-chaos
echo ""
echo "Services:"
kubectl get svc -n ai-sre-chaos
echo ""
echo "Access:"
echo "  API Gateway: http://localhost:30080"
echo "  Prometheus:  http://localhost:30090/graph"
echo "  Grafana:     http://localhost:30300 admin/admin"
