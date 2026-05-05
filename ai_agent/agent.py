import os
import time
import requests
import json
import re
import subprocess
from dotenv import load_dotenv
from kubernetes import client as k8s_client, config as k8s_config
from datetime import datetime

# Load environment variables
load_dotenv()

# --- CONFIGURATION ---
PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://localhost:30090")
LOKI_URL = os.getenv("LOKI_URL", "http://localhost:30100")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
MIN_CONFIDENCE = int(os.getenv("MIN_CONFIDENCE", "80"))
NAMESPACE = os.getenv("K8S_NAMESPACE", "ai-sre-chaos")
HEALTH_URL = os.getenv("HEALTH_URL", "http://localhost:30080/health")
ACTION_LOG = os.getenv("ACTION_LOG", "ai_agent_actions.log")

# --- KUBERNETES SETUP ---
try:
    k8s_config.load_kube_config()
    print("[INFO] Kubernetes configuration loaded.")
except Exception as e:
    print(f"[WARNING] Could not load Kubernetes config: {e}")

def get_prometheus_metrics():
    """Fetch basic metrics from Prometheus"""
    print("[INFO] Fetching metrics from Prometheus...")
    try:
        query = '{__name__=~".*_request_count_total|.*_request_latency_seconds_count"}'
        response = requests.get(f"{PROMETHEUS_URL}/api/v1/query", params={'query': query})
        if response.status_code == 200:
            return json.dumps(response.json()['data']['result'], indent=2)
        return f"Error: {response.status_code}"
    except Exception as e:
        return f"Failed to connect: {str(e)}"

def get_loki_logs():
    """Fetch recent error logs from Loki — queries all known service job labels."""
    print("[INFO] Fetching logs from Loki...")
    try:
        query = '{job=~"api_gateway|order_service|payment_service|user_service"}'
        params = {'query': query, 'limit': 50, 'direction': 'backward'}
        response = requests.get(f"{LOKI_URL}/loki/api/v1/query_range", params=params, timeout=5)
        if response.status_code == 200:
            results = response.json()['data']['result']
            if not results:
                return "No recent logs found in Loki for known services."
            return json.dumps(results, indent=2)
        return f"Loki error: HTTP {response.status_code} — {response.text[:200]}"
    except Exception as e:
        return f"Failed to connect to Loki: {str(e)}"

def execute_healing_action(decision):
    """Execute an approved healing command after safety checks."""
    confidence = int(decision.get("confidence", 0))
    action_type = decision.get("action_type", "investigate")
    command = decision.get("command", "")

    if action_type == "investigate":
        print("[HEALING] AI requested investigation only. No command executed.")
        log_action(decision, "skipped_investigate")
        return

    if confidence <= MIN_CONFIDENCE:
        print(f"[SAFETY] Confidence {confidence} is not above {MIN_CONFIDENCE}. Skipping execution.")
        log_action(decision, "skipped_low_confidence")
        return

    if not is_command_allowed(command):
        print(f"[SAFETY] Command is not allowed: {command}")
        log_action(decision, "skipped_disallowed_command")
        return

    if DRY_RUN:
        print(f"[DRY-RUN] Would execute: {command}")
        log_action(decision, "dry_run")
        return

    print(f"[HEALING] Executing: {command}")
    result = subprocess.run(command.split(), capture_output=True, text=True, timeout=60)
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    log_action(decision, f"executed_exit_{result.returncode}")
    verify_recovery()


def is_command_allowed(command):
    allowed_prefixes = [
        f"kubectl rollout restart deployment/",
        f"kubectl scale deployment/",
        f"kubectl delete pod",
    ]
    return any(command.startswith(prefix) for prefix in allowed_prefixes) and f" -n {NAMESPACE}" in command


def verify_recovery():
    print("[VERIFY] Checking service recovery...")
    try:
        response = requests.get(HEALTH_URL, timeout=10)
        if response.status_code == 200:
            print("[VERIFY] Recovery check passed.")
        else:
            print(f"[VERIFY] Recovery check failed with HTTP {response.status_code}.")
    except Exception as exc:
        print(f"[VERIFY] Recovery check failed: {exc}")


def log_action(decision, status):
    entry = {
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "dry_run": DRY_RUN,
        "decision": decision,
    }
    with open(ACTION_LOG, "a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")

def analyze_with_ai(metrics, logs):
    """Send data to OpenAI for analysis"""
    if not OPENAI_API_KEY:
        print("[WARNING] OPENAI_API_KEY not found. Skipping AI analysis.")
        return

    print("[INFO] Sending data to AI for Analysis via OpenRouter...")
    
    system_prompt = """
    You are an autonomous Senior Site Reliability Engineer (SRE). 
    Analyze the provided Prometheus metrics and Loki logs.
    
    You MUST output only this strict JSON object:
    {
      "issue": "short description",
      "root_cause": "cause",
      "severity": "low | medium | high | critical",
      "recommended_fix": "explanation",
      "action_type": "restart | scale | config_change | investigate",
      "command": "exact executable command",
      "confidence": 0-100
    }

    Allowed commands must use kubectl, include namespace -n ai-sre-chaos, and be one of:
    kubectl rollout restart deployment/<name> -n ai-sre-chaos
    kubectl scale deployment/<name> --replicas=<number> -n ai-sre-chaos
    kubectl delete pod <name> -n ai-sre-chaos

    If the system appears healthy or evidence is weak, use action_type "investigate",
    command "", and confidence below 80.
    """
    
    user_prompt = f"### Prometheus Metrics:\n{metrics}\n\n### Loki Logs:\n{logs}\n\nAnalyze this data and return the JSON."
    
    try:
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:3000",
            "X-Title": "AI SRE Chaos System"
        }
        
        payload = {
            "model": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.1
        }
        
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        message_data = response.json()['choices'][0]['message']
        ai_message = message_data.get('content')
        
        if not ai_message:
            ai_message = message_data.get('reasoning', "")
        
        print("\n" + "="*50)
        print(">>> AI RAW RESPONSE <<<")
        print(ai_message)
        print("="*50)
        
        # Try to extract JSON from the AI message using Regex
        json_match = re.search(r'\{.*\}', ai_message, re.DOTALL)
        if json_match:
            ai_json = json.loads(json_match.group())
            print(f"\n[AI ISSUE]: {ai_json.get('issue')}")
            print(f"[AI RCA]: {ai_json.get('root_cause')}")
            execute_healing_action(ai_json)
        else:
            print("[ERROR] AI did not return a valid JSON object.")
            
    except Exception as e:
        print(f"AI Analysis Failed: {str(e)}")

# --- MAIN EXECUTION ---
if __name__ == "__main__":
    print("[START] Starting Autonomous AI SRE Agent in Loop Mode...")
    print("Press Ctrl+C to stop.")
    
    while True:
        print("\n" + "-"*30)
        print(f"[TICK] Running check at {datetime.now().strftime('%H:%M:%S')}")
        
        metrics_data = get_prometheus_metrics()
        logs_data = get_loki_logs()
        
        analyze_with_ai(metrics_data, logs_data)
        
        print("[SLEEP] Waiting 60 seconds before next check...")
        time.sleep(60)
