kubectl delete chaosengine payment-memory-hog -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos/payment-memory-hog.yaml
kubectl get chaosengines -n ai-sre-chaos
