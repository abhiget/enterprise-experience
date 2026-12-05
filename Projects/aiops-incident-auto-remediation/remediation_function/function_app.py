"""Sanitized Azure Function App for deterministic AIOps auto-remediation.

Only executes pre-approved, bounded remediation handlers from ALLOWED_HANDLERS.
High-impact or unrecognized requests are rejected and routed to SRE escalation.
"""

import json
import logging
from typing import Callable, Dict


def handle_restart_stalled_worker(payload: dict) -> dict:
    target = payload.get("resource_id", "unknown")
    logging.info("Executing bounded worker restart for %s", target)
    return {"status": "remediated", "action": "restart_stalled_worker", "target": target}


def handle_clear_ephemeral_cache(payload: dict) -> dict:
    target = payload.get("resource_id", "unknown")
    logging.info("Clearing ephemeral cache for %s", target)
    return {"status": "remediated", "action": "clear_ephemeral_cache", "target": target}


def handle_recycle_unhealthy_pod(payload: dict) -> dict:
    target = payload.get("resource_id", "unknown")
    logging.info("Recycling unhealthy pod for %s", target)
    return {"status": "remediated", "action": "recycle_unhealthy_pod", "target": target}


ALLOWED_HANDLERS: Dict[str, Callable[[dict], dict]] = {
    "restart_stalled_worker": handle_restart_stalled_worker,
    "clear_ephemeral_cache": handle_clear_ephemeral_cache,
    "recycle_unhealthy_pod": handle_recycle_unhealthy_pod,
}


def dispatch_remediation(request_body: dict) -> tuple[int, str]:
    """Validate action_id against allowlist before executing any remediation."""
    action_id = request_body.get("action_id")
    handler = ALLOWED_HANDLERS.get(action_id)
    if handler is None:
        return 403, json.dumps({
            "status": "escalate_sre",
            "reason": f"Action '{action_id}' is not allowlisted for automated remediation.",
        })

    result = handler(request_body)
    return 200, json.dumps(result)
