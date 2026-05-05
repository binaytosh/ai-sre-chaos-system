$ErrorActionPreference = "Stop"

$Kind = ".\.tools\kind.exe"
$ClusterName = "ai-sre-multinode"
$ImageName = "aisrechaossystem-web:latest"

function Run-Checked {
  param(
    [Parameter(Mandatory=$true)][string]$FilePath,
    [Parameter(Mandatory=$true)][string[]]$Arguments
  )
  & $FilePath @Arguments
  if ($LASTEXITCODE -ne 0) {
    throw "Command failed: $FilePath $($Arguments -join ' ')"
  }
}

if (-not (Test-Path $Kind)) {
  New-Item -ItemType Directory -Force -Path .tools | Out-Null
  $release = Invoke-RestMethod -Uri "https://api.github.com/repos/kubernetes-sigs/kind/releases/latest" -Headers @{ "User-Agent" = "codex" }
  $asset = $release.assets | Where-Object { $_.name -eq "kind-windows-amd64" } | Select-Object -First 1
  Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $Kind
}

Run-Checked "docker" @("build", "-t", $ImageName, ".")

$clusters = & $Kind get clusters
if ($clusters -notcontains $ClusterName) {
  Run-Checked $Kind @("create", "cluster", "--config", "k8s/kind-multinode.yaml")
}

Run-Checked "kubectl" @("config", "use-context", "kind-$ClusterName")
Run-Checked "kubectl" @("wait", "--for=condition=Ready", "nodes", "--all", "--timeout=240s")
Run-Checked $Kind @("load", "docker-image", $ImageName, "--name", $ClusterName)

Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\namespace.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\pvc.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\configmap-prometheus.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\deployment-loki.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\deployment-fastapi.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\deployment-prometheus.yaml")
Run-Checked "kubectl" @("apply", "--request-timeout=120s", "--validate=false", "-f", "k8s\deployment-grafana.yaml")

Run-Checked "kubectl" @("rollout", "status", "deployment/postgres", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/user-service", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/payment-service", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/order-service", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/api-gateway", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/prometheus", "-n", "ai-sre-chaos", "--timeout=240s")
Run-Checked "kubectl" @("rollout", "status", "deployment/grafana", "-n", "ai-sre-chaos", "--timeout=240s")

kubectl get nodes -o wide
kubectl get pods -n ai-sre-chaos -o wide
kubectl get svc -n ai-sre-chaos

Write-Output ""
Write-Output "Access on multi-node kind:"
Write-Output "  API Gateway: http://127.0.0.1:31080"
Write-Output "  Prometheus:  http://127.0.0.1:31090/graph"
Write-Output "  Grafana:     http://127.0.0.1:31300 admin/admin"
