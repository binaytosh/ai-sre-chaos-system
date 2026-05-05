kubectl delete chaosengine api-gateway-pod-delete -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos/pod-delete-api-gateway.yaml
kubectl get chaosengines -n ai-sre-chaos
kubectl get pods -n ai-sre-chaos
