kubectl delete chaosengine payment-cpu-hog -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos/payment-cpu-hog.yaml
kubectl get chaosengines -n ai-sre-chaos
