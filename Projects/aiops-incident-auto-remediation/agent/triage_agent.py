"""Sanitized AIOps log triage & context-enrichment agent.

Consumes telemetry events from Azure Event Hubs, enriches context,
classifies severity/predictive risk via Azure AI Foundry, and routes
routine issues to an allowlisted Azure Function remediation endpoint
or escalates high-impact/unresolved incidents to SRE on-call.
"""

from dataclasses import dataclass
import json
import os
from typing import Any, Dict, List


ALLOWED_AUTO_ACTIONS = {
    "restart_stalled_worker",
    "clear_ephemeral_cache",
    "recycle_unhealthy_pod",
}


@dataclass
class TriageDecision:
    severity: str  # minor_routine | incident | major_incident | predictive_risk
    route: str     # auto_remediate | escalate_sre
    action_id: str | None
    summary: str
    enriched_context: Dict[str, Any]


def enrich_event_context(raw_events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate burst telemetry records and attach normalized metadata."""
    if not raw_events:
        return {"event_count": 0, "resources": [], "sample_errors": []}

    resources = sorted({e.get("resourceId", "unknown") for e in raw_events})
    sample_errors = [e.get("message", "")[:240] for e in raw_events[:5]]
    return {
        "event_count": len(raw_events),
        "resources": resources,
        "environment": raw_events[0].get("environment", "non-prod"),
        "sample_errors": sample_errors,
    }


def classify_and_route(context: Dict[str, Any]) -> TriageDecision:
    """Classify enriched telemetry and decide auto-remediation vs. SRE escalation.

    In production, this delegates structured reasoning to an Azure AI Foundry
    deployment using Managed Identity auth (AZURE_AI_FOUNDRY_ENDPOINT).
    """
    _endpoint = os.getenv("AZURE_AI_FOUNDRY_ENDPOINT", "https://placeholder.services.ai.azure.com")
    errors_joined = " ".join(context.get("sample_errors", [])).lower()

    if "oomkilled" in errors_joined or "worker stalled" in errors_joined:
        action = "recycle_unhealthy_pod"
        if action in ALLOWED_AUTO_ACTIONS and context.get("event_count", 0) < 10:
            return TriageDecision(
                severity="minor_routine",
                route="auto_remediate",
                action_id=action,
                summary="Routine pod stall detected; triggering allowlisted recycle to avoid on-call page.",
                enriched_context=context,
            )

    return TriageDecision(
        severity="major_incident" if context.get("event_count", 0) >= 10 else "incident",
        route="escalate_sre",
        action_id=None,
        summary="High-impact or non-allowlisted failure pattern; escalating enriched context to SRE on-call.",
        enriched_context=context,
    )


if __name__ == "__main__":
    sample_batch = [
        {"resourceId": "/subscriptions/0000/rg-demo/aks-node-1", "environment": "staging", "message": "Worker stalled: heartbeat timeout"},
    ]
    enriched = enrich_event_context(sample_batch)
    decision = classify_and_route(enriched)
    print(json.dumps(decision.__dict__, indent=2))
