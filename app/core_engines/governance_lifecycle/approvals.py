"""Approval binding contract helpers."""

from __future__ import annotations

from datetime import datetime

from .enums import ActorType, ApprovalDecision
from .exceptions import ApprovalBindingError
from .models import ApprovalBinding, GovernanceAction, new_id, utc_now


def create_approval_binding(
    action: GovernanceAction,
    *,
    decision: ApprovalDecision,
    approver_type: ActorType,
    approver_id: str,
    approval_scope: str = "governance_action",
    expires_at: datetime | None = None,
    policy_reference: str | None = None,
    evidence_reference: str | None = None,
    approval_id: str | None = None,
) -> ApprovalBinding:
    return ApprovalBinding(
        approval_id=approval_id or new_id("appr"),
        governance_action_id=action.governance_action_id,
        approved_action_version=action.action_version,
        approved_action_hash=action.action_hash,
        approval_scope=approval_scope,
        decision=decision,
        approver_type=approver_type,
        approver_id=approver_id,
        approved_at=utc_now(),
        expires_at=expires_at,
        policy_reference=policy_reference,
        evidence_reference=evidence_reference,
    )


def assert_valid_approval(action: GovernanceAction, approval: ApprovalBinding | None) -> None:
    if approval is None:
        raise ApprovalBindingError("approval binding is required")
    if approval.governance_action_id != action.governance_action_id:
        raise ApprovalBindingError("approval is bound to a different governance action")
    if not approval.is_approved:
        raise ApprovalBindingError("approval is not active and approved")
    if approval.is_expired():
        raise ApprovalBindingError("approval is expired")
    if approval.approved_action_version != action.action_version:
        raise ApprovalBindingError("approval version does not match action version")
    if approval.approved_action_hash != action.action_hash:
        raise ApprovalBindingError("approval hash does not match action hash")
