# Kubernetes Commands Reference

This is a quick reference for common kubectl commands for Phase 5.

## Cluster & Context

```powershell
# Show current cluster context
kubectl config current-context

# List all contexts
kubectl config get-contexts

# Switch context
kubectl config use-context <context-name>

# View cluster info
kubectl cluster-info
```

## Namespaces

```powershell
# Create namespace
kubectl create namespace ai-sre-chaos

# List namespaces
kubectl get namespaces

# Delete namespace (deletes all resources in it!)
kubectl delete namespace ai-sre-chaos
```

## Deployments & Pods

```powershell
# List deployments
kubectl get deployments -n ai-sre-chaos

# List pods
kubectl get pods -n ai-sre-chaos

# View detailed pod info
kubectl describe pod <pod-name> -n ai-sre-chaos

# View pod logs
kubectl logs <pod-name> -n ai-sre-chaos

# Follow logs (like tail -f)
kubectl logs -f <pod-name> -n ai-sre-chaos

# Logs from all pods with label
kubectl logs -n ai-sre-chaos -l app=fastapi-app --all-containers=true
```

## Services

```powershell
# List services
kubectl get svc -n ai-sre-chaos

# Describe service
kubectl describe svc <service-name> -n ai-sre-chaos

# Port forward to access service
kubectl port-forward -n ai-sre-chaos svc/<service-name> <local-port>:<service-port>
```

## Scaling

```powershell
# Scale deployment
kubectl scale deployment <deployment-name> -n ai-sre-chaos --replicas=3

# View current replicas
kubectl get deployment <deployment-name> -n ai-sre-chaos -o wide
```

## Resources

```powershell
# View resource usage (requires metrics-server)
kubectl top nodes
kubectl top pods -n ai-sre-chaos

# View resource requests and limits
kubectl describe pod <pod-name> -n ai-sre-chaos | grep -A 5 "Requests\|Limits"
```

## Debugging

```powershell
# Exec into container
kubectl exec -it <pod-name> -n ai-sre-chaos -- /bin/bash

# Port forward to local port
kubectl port-forward -n ai-sre-chaos pod/<pod-name> 8000:8000

# Get all resources
kubectl get all -n ai-sre-chaos

# Get events in namespace
kubectl get events -n ai-sre-chaos --sort-by='.lastTimestamp'
```

## Manifests

```powershell
# Apply manifests
kubectl apply -f k8s/namespace.yaml

# Apply all manifests in directory
kubectl apply -f k8s/

# Delete resources
kubectl delete -f k8s/namespace.yaml

# View applied manifest
kubectl get deployment <deployment-name> -n ai-sre-chaos -o yaml
```

## Useful Tips

```powershell
# Watch pods for changes
kubectl get pods -n ai-sre-chaos --watch

# Get output in YAML or JSON
kubectl get pod <pod-name> -n ai-sre-chaos -o yaml
kubectl get pod <pod-name> -n ai-sre-chaos -o json

# Edit resource directly
kubectl edit deployment <deployment-name> -n ai-sre-chaos
```

## For Windows WSL/PowerShell

If using PowerShell, replace forward slashes with backslashes:

```powershell
# Linux/Mac
kubectl apply -f k8s/namespace.yaml

# Windows
kubectl apply -f k8s\namespace.yaml
```
