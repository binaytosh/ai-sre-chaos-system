$ErrorActionPreference = "Continue"
kubectl config use-context kind-ai-sre-multinode

$litmusRuns = @(
  @{Name="api-gateway-pod-delete"; File="chaos\pod-delete-api-gateway.yaml"; Verify="api-gateway"},
  @{Name="payment-pod-delete"; File="chaos\payment-pod-delete.yaml"; Verify="payment-service"},
  @{Name="payment-cpu-hog"; File="chaos\payment-cpu-hog.yaml"; Verify="payment-service"},
  @{Name="payment-memory-hog"; File="chaos\payment-memory-hog.yaml"; Verify="payment-service"},
  @{Name="payment-network-latency"; File="chaos\payment-network-latency.yaml"; Verify="payment-service"},
  @{Name="payment-network-loss"; File="chaos\payment-network-loss.yaml"; Verify="payment-service"},
  @{Name="payment-container-kill"; File="chaos\payment-container-kill.yaml"; Verify="payment-service"},
  @{Name="postgres-pod-delete"; File="chaos\postgres-pod-delete.yaml"; Verify="postgres"},
  @{Name="node-cpu-hog"; File="chaos\node-cpu-hog.yaml"; Verify="api-gateway"},
  @{Name="node-memory-hog"; File="chaos\node-memory-hog.yaml"; Verify="api-gateway"}
)

foreach ($run in $litmusRuns) {
  Write-Output "=== RUN $($run.Name) ==="
  kubectl delete chaosengine $run.Name -n ai-sre-chaos --ignore-not-found
  kubectl apply -f $run.File
  Start-Sleep -Seconds 100
  kubectl describe chaosengine $run.Name -n ai-sre-chaos | Select-String -Pattern "Engine Status|Verdict|Status:|Summary|ChaosEngineCompleted|ExperimentJobCreate|ChaosInject|Error" -Context 0,1
  kubectl rollout status deployment/$($run.Verify) -n ai-sre-chaos --timeout=180s
  try {
    Invoke-RestMethod -Uri "http://127.0.0.1:31080/health" | ConvertTo-Json -Compress
  } catch {
    Write-Output $_.Exception.Message
  }
}

Write-Output "=== HTTP 503 ==="
kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=1 -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos --timeout=180s
1..3 | ForEach-Object {
  try {
    Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:31080/checkout" -ContentType "application/json" -Body '{"user_id":1,"item":"kind-http-503-test","amount":9.99}' | ConvertTo-Json -Compress
  } catch {
    "HTTP $($_.Exception.Response.StatusCode.value__)"
  }
}
kubectl set env deployment/payment-service PAYMENT_FAILURE_RATE=0.20 -n ai-sre-chaos
kubectl rollout status deployment/payment-service -n ai-sre-chaos --timeout=180s

Write-Output "=== DB SLOW QUERY ==="
kubectl delete job db-slow-query -n ai-sre-chaos --ignore-not-found
kubectl apply -f chaos\db-slow-query-job.yaml
kubectl wait --for=condition=complete job/db-slow-query -n ai-sre-chaos --timeout=90s
kubectl logs job/db-slow-query -n ai-sre-chaos

Write-Output "=== CRASH LOOP ==="
kubectl patch deployment payment-service -n ai-sre-chaos --type json --patch-file chaos\payment-crashloop-patch.json
Start-Sleep -Seconds 70
kubectl get pods -n ai-sre-chaos -l app=payment-service
kubectl apply -f k8s\deployment-fastapi.yaml
kubectl rollout status deployment/payment-service -n ai-sre-chaos --timeout=180s

Write-Output "=== SUMMARY ==="
$r = kubectl get chaosresults -n ai-sre-chaos -o json | ConvertFrom-Json
$r.items | ForEach-Object {
  [PSCustomObject]@{
    Name=$_.metadata.name
    Verdict=$_.status.experimentStatus.verdict
    Phase=$_.status.experimentStatus.phase
    ErrorCode=$_.status.experimentStatus.errorOutput.errorCode
  }
} | Format-Table -AutoSize

kubectl get pods -n ai-sre-chaos
Invoke-RestMethod -Uri "http://127.0.0.1:31080/health"
