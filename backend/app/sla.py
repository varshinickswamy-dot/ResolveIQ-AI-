"""Transparent priority-based SLA exposure calculations; not a trained predictor."""
from datetime import datetime, timezone

SLA_TARGET_HOURS = {"critical": 1, "high": 4, "medium": 24, "low": 72}
ACTIVE_STATUSES = {"open", "investigating"}

def assess_sla(incident, now=None):
    now = now or datetime.now(timezone.utc)
    created = incident.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    target_hours = SLA_TARGET_HOURS.get(incident.priority, 24)
    target_seconds = target_hours * 3600
    elapsed = max(0.0, (now - created).total_seconds())
    remaining = target_seconds - elapsed
    if incident.status not in ACTIVE_STATUSES:
        risk = "not_applicable"
    elif remaining <= 0:
        risk = "breached"
    elif remaining <= target_seconds * 0.2:
        risk = "at_risk"
    else:
        risk = "on_track"
    return {
        "incident_id": incident.id, "title": incident.title,
        "priority": incident.priority, "status": incident.status,
        "sla_target_hours": target_hours,
        "elapsed_hours": round(elapsed / 3600, 2),
        "remaining_hours": round(max(0.0, remaining) / 3600, 2),
        "breached_by_hours": round(max(0.0, -remaining) / 3600, 2),
        "risk": risk, "created_at": created.isoformat(),
    }

def build_sla_overview(incidents, now=None):
    items = [assess_sla(item, now) for item in incidents]
    order = {"breached": 0, "at_risk": 1, "on_track": 2, "not_applicable": 3}
    items.sort(key=lambda item: (order[item["risk"]], item["remaining_hours"]))
    return {
        "summary": {
            "active_incidents": sum(i["risk"] != "not_applicable" for i in items),
            "breached": sum(i["risk"] == "breached" for i in items),
            "at_risk": sum(i["risk"] == "at_risk" for i in items),
            "on_track": sum(i["risk"] == "on_track" for i in items),
        },
        "targets_hours": SLA_TARGET_HOURS,
        "items": items,
        "method": "Deterministic SLA exposure calculation; not an ML prediction.",
        "disclaimer": "Targets are demonstration defaults. Configure them to match contractual SLAs before operational use.",
    }
