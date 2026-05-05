"""
RCA (Root Cause Analysis) Report Server
Phase 10: RCA dashboard & reports endpoint

Run with:
    cd ai_agent
    uvicorn rca_server:rca_app --host 0.0.0.0 --port 8080

Endpoints:
    GET /         — server info
    GET /rca      — full list of all AI agent decisions
    GET /rca/summary — aggregate stats (severity, action types, outcomes)
    GET /health   — health probe
"""

import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
ACTION_LOG = os.getenv("ACTION_LOG", "ai_agent_actions.log")
INCIDENTS_MD = os.getenv(
    "INCIDENTS_MD",
    str(Path(__file__).parent.parent / "ai-context" / "INCIDENTS.md"),
)

rca_app = FastAPI(
    title="AI SRE — RCA Report Server",
    description="Exposes AI agent decisions and incident history as REST endpoints.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class AgentDecision(BaseModel):
    timestamp: str
    status: str
    dry_run: bool
    issue: Optional[str] = None
    root_cause: Optional[str] = None
    severity: Optional[str] = None
    recommended_fix: Optional[str] = None
    action_type: Optional[str] = None
    command: Optional[str] = None
    confidence: Optional[int] = None


class RCASummary(BaseModel):
    total_decisions: int
    dry_run_count: int
    live_execution_count: int
    skipped_count: int
    severity_breakdown: dict
    action_type_breakdown: dict
    outcome_breakdown: dict
    avg_confidence: float


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _load_action_log() -> List[AgentDecision]:
    log_path = Path(ACTION_LOG)
    if not log_path.exists():
        return []
    decisions = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
            decision = entry.get("decision", {})
            decisions.append(
                AgentDecision(
                    timestamp=entry.get("timestamp", ""),
                    status=entry.get("status", ""),
                    dry_run=entry.get("dry_run", True),
                    issue=decision.get("issue"),
                    root_cause=decision.get("root_cause"),
                    severity=decision.get("severity"),
                    recommended_fix=decision.get("recommended_fix"),
                    action_type=decision.get("action_type"),
                    command=decision.get("command"),
                    confidence=decision.get("confidence"),
                )
            )
        except Exception:
            continue
    return decisions


def _load_incidents_md() -> str:
    path = Path(INCIDENTS_MD)
    if not path.exists():
        return "INCIDENTS.md not found."
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@rca_app.get("/health")
def health():
    return {"status": "healthy", "service": "rca-server"}


@rca_app.get("/")
def root():
    return {
        "service": "AI SRE RCA Report Server",
        "endpoints": {
            "GET /rca": "Full list of AI agent decisions",
            "GET /rca/summary": "Aggregated stats and severity breakdown",
            "GET /rca/incidents": "Raw content of ai-context/INCIDENTS.md",
            "GET /rca/html": "Human-readable HTML report",
        },
    }


@rca_app.get("/rca", response_model=List[AgentDecision])
def get_rca():
    """Return all AI agent decisions from the action log, newest first."""
    decisions = _load_action_log()
    return list(reversed(decisions))


@rca_app.get("/rca/summary", response_model=RCASummary)
def get_rca_summary():
    """Return aggregated statistics across all AI decisions."""
    decisions = _load_action_log()
    if not decisions:
        raise HTTPException(status_code=404, detail="No agent decisions logged yet.")

    severities = Counter(d.severity for d in decisions if d.severity)
    action_types = Counter(d.action_type for d in decisions if d.action_type)
    outcomes = Counter(d.status for d in decisions)
    confidences = [d.confidence for d in decisions if d.confidence is not None]
    dry_runs = sum(1 for d in decisions if d.dry_run)
    live = sum(1 for d in decisions if not d.dry_run and d.status.startswith("executed"))
    skipped = sum(1 for d in decisions if "skipped" in d.status)

    return RCASummary(
        total_decisions=len(decisions),
        dry_run_count=dry_runs,
        live_execution_count=live,
        skipped_count=skipped,
        severity_breakdown=dict(severities),
        action_type_breakdown=dict(action_types),
        outcome_breakdown=dict(outcomes),
        avg_confidence=round(sum(confidences) / len(confidences), 1) if confidences else 0.0,
    )


@rca_app.get("/rca/incidents")
def get_incidents():
    """Return raw Incidents.md content."""
    return {"content": _load_incidents_md()}


@rca_app.get("/rca/html", response_class=HTMLResponse)
def get_rca_html():
    """Human-readable HTML RCA report."""
    decisions = list(reversed(_load_action_log()))
    rows = ""
    for d in decisions:
        sev_color = {
            "critical": "#ff4444",
            "high": "#ff8800",
            "medium": "#ffcc00",
            "low": "#44cc44",
        }.get(str(d.severity).lower(), "#888")
        rows += f"""
        <tr>
            <td>{d.timestamp[:19]}</td>
            <td><span style="color:{sev_color};font-weight:bold">{d.severity or "—"}</span></td>
            <td>{d.issue or "—"}</td>
            <td>{d.action_type or "—"}</td>
            <td>{d.confidence or "—"}</td>
            <td>{d.status}</td>
            <td><code>{d.command or "—"}</code></td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>AI SRE — RCA Report</title>
  <style>
    body {{ font-family: 'Segoe UI', sans-serif; background: #0d1117; color: #c9d1d9; margin: 0; padding: 20px; }}
    h1 {{ color: #58a6ff; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
    th {{ background: #161b22; color: #58a6ff; padding: 10px; text-align: left; border-bottom: 2px solid #30363d; }}
    td {{ padding: 8px 10px; border-bottom: 1px solid #21262d; font-size: 13px; }}
    tr:hover td {{ background: #161b22; }}
    code {{ background: #161b22; padding: 2px 6px; border-radius: 4px; color: #79c0ff; }}
    .badge {{ padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: bold; }}
  </style>
</head>
<body>
  <h1>🤖 AI SRE — Root Cause Analysis Report</h1>
  <p>Total decisions: <strong>{len(decisions)}</strong></p>
  <table>
    <thead>
      <tr>
        <th>Timestamp</th><th>Severity</th><th>Issue</th>
        <th>Action</th><th>Confidence</th><th>Status</th><th>Command</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>"""
    return html
