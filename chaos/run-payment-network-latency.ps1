kubectl delete chaosengine payment-network-latency -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos/payment-network-latency.yaml
kubectl get chaosengines -n ai-sre-chaos
