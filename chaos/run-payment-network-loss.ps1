kubectl delete chaosengine payment-network-loss -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos/payment-network-loss.yaml
kubectl get chaosengines -n ai-sre-chaos
