"""Synthetic fixtures for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from .models import GovernanceAction


def duplicate_payment_review_action() -> GovernanceAction:
    return GovernanceAction.create(
        governance_action_id="ga_buildweek_demo_duplicate_payment_001",
        action_type="duplicate_payment_review",
        title="Build Week demo duplicate payment review",
        intent="Hold a suspected duplicate payment for human review and record a no-op governance lifecycle.",
        tenant_scope="demo-tenant",
        subject_type="payment_batch",
        subject_id="buildweek-demo-duplicate-payment-001",
        payload_schema_version="1.0",
        payload={
            "synthetic_data": True,
            "demo_only": True,
            "production_action": False,
            "external_side_effects_allowed": False,
            "business_decision": "hold_for_manual_review",
            "risk_score": 86,
            "trust_score": 42,
            "business_impact_score": 78,
            "evidence": [
                {"type": "invoice_match", "value": "same vendor, amount, and due date"},
                {"type": "payment_history", "value": "similar payment observed in prior synthetic batch"},
                {"type": "validation_gap", "value": "second-source confirmation missing"},
            ],
        },
        created_by="buildweek-demo",
        metadata={
            "fixture": "duplicate_payment_review",
            "synthetic_data": True,
            "demo_only": True,
            "has_sensitive_material": False,
            "contains_full_ip": False,
            "contains_customer_data": False,
        },
    )
