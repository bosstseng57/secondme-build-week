"""Compatibility adapters for existing governance records.

Adapters are isolated: they accept plain dictionaries and never read/write
production database state.
"""

from __future__ import annotations

from typing import Any

from .models import GovernanceAction


def governance_event_dict_to_action(event: dict[str, Any]) -> GovernanceAction:
    evidence = event.get("evidence_json") if isinstance(event.get("evidence_json"), dict) else {}
    payload = {
        "business_decision": evidence.get("business_decision", "hold_for_manual_review"),
        "business_domain": event.get("business_domain"),
        "entity_id": event.get("entity_id"),
        "entity_type": event.get("entity_type"),
        "event_id": event.get("id"),
        "event_type": event.get("event_type"),
        "evidence": evidence,
        "risk_score": event.get("risk_score"),
        "trust_score": event.get("trust_score"),
        "synthetic_data": bool(evidence.get("synthetic_data")),
    }
    action = GovernanceAction.create(
        governance_action_id=f"ga_legacy_event_{event.get('id') or 'unpersisted'}",
        action_type=str(event.get("event_type") or "governance_review"),
        title=str(event.get("summary") or event.get("event_type") or "Governance action"),
        intent="Review governance event and record no-op lifecycle decision.",
        payload=payload,
        tenant_scope=event.get("tenant_id"),
        subject_type=event.get("entity_type"),
        subject_id=event.get("entity_id"),
        created_by="compatibility_adapter",
        metadata={
            "adapter": "governance_event_dict_to_action",
            "source_system": event.get("source_system"),
            "legacy_status": event.get("status"),
            "lossy_mapping": False,
            "production_action": False,
        },
    )
    action.risk_reference = f"governance_event:{event.get('id')}:risk"
    action.trust_reference = f"governance_event:{event.get('id')}:trust"
    action.approval_requirement = {
        "required": True,
        "reason": "governance lifecycle no-op review",
        "policy_reference": "governance_lifecycle_v0.1_noop",
    }
    return action
