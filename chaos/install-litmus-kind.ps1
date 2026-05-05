$ErrorActionPreference = "Stop"

kubectl config use-context kind-ai-sre-multinode
kubectl create namespace litmus --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f https://litmuschaos.github.io/litmus/litmus-operator-latest.yaml

$faults = @(
  "pod-delete",
  "pod-cpu-hog-exec",
  "pod-memory-hog-exec",
  "pod-network-latency",
  "pod-network-loss",
  "container-kill",
  "node-cpu-hog",
  "node-memory-hog"
)

foreach ($fault in $faults) {
  kubectl apply -n ai-sre-chaos -f "https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/$fault/fault.yaml"
}

kubectl apply -f chaos\pod-delete-rbac.yaml
kubectl apply -f chaos\chaos-rbac.yaml
kubectl apply -f chaos\node-chaos-rbac.yaml

kubectl get pods -n litmus
kubectl get chaosexperiments -n ai-sre-chaos
