kubectl create namespace litmus --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f https://litmuschaos.github.io/litmus/litmus-operator-latest.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-delete/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-cpu-hog-exec/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-memory-hog-exec/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-network-latency/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/pod-network-loss/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/container-kill/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/node-cpu-hog/fault.yaml
kubectl apply -n ai-sre-chaos -f https://raw.githubusercontent.com/litmuschaos/chaos-charts/master/faults/kubernetes/node-memory-hog/fault.yaml
kubectl apply -f chaos/pod-delete-rbac.yaml
kubectl apply -f chaos/chaos-rbac.yaml
kubectl apply -f chaos/node-chaos-rbac.yaml
kubectl get pods -n litmus
kubectl get chaosexperiments -n ai-sre-chaos
