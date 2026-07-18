"""Pure domain models for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from .enums import (
    ActorType,
    ApprovalDecision,
    CloseoutDisposition,
    LifecycleState,
    ValidationOutcome,
)
from .hashing import compute_action_hash


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"


@dataclass(frozen=True)
class TransitionRecord:
    transition_id: str
    governance_action_id: str
    from_state: LifecycleState
    to_state: LifecycleState
    action_version: int
    action_hash: str
    actor_type: ActorType
    actor_id: str
    reason: str
    occurred_at: datetime
    correlation_id: str
    causation_id: str | None = None
    evidence_references: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GovernanceAction:
    governance_action_id: str
    action_type: str
    tenant_scope: str | None
    subject_type: str | None
    subject_id: str | None
    title: str
    intent: str
    payload: dict[str, Any]
    payload_schema_version: str = "1.0"
    action_version: int = 1
    action_hash: str = ""
    lifecycle_state: LifecycleState = LifecycleState.DRAFT
    risk_reference: str | None = None
    trust_reference: str | None = None
    approval_requirement: dict[str, Any] | None = None
    active_approval_id: str | None = None
    dispatch_id: str | None = None
    validation_id: str | None = None
    closeout_id: str | None = None
    correlation_id: str = ""
    causation_id: str | None = None
    created_by: str = "system"
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        *,
        action_type: str,
        title: str,
        intent: str,
        payload: dict[str, Any],
        tenant_scope: str | None = None,
        subject_type: str | None = None,
        subject_id: str | None = None,
        payload_schema_version: str = "1.0",
        created_by: str = "system",
        correlation_id: str | None = None,
        metadata: dict[str, Any] | None = None,
        governance_action_id: str | None = None,
    ) -> "GovernanceAction":
        action = cls(
            governance_action_id=governance_action_id or new_id("ga"),
            action_type=action_type,
            tenant_scope=tenant_scope,
            subject_type=subject_type,
            subject_id=subject_id,
            title=title,
            intent=intent,
            payload=dict(payload),
            payload_schema_version=payload_schema_version,
            created_by=created_by,
            correlation_id=correlation_id or new_id("corr"),
            metadata=dict(metadata or {}),
        )
        action.refresh_hash()
        return action

    def refresh_hash(self) -> None:
        self.action_hash = compute_action_hash(
            action_type=self.action_type,
            intent=self.intent,
            payload=self.payload,
            tenant_scope=self.tenant_scope,
            subject_type=self.subject_type,
            subject_id=self.subject_id,
            payload_schema_version=self.payload_schema_version,
        )
        self.updated_at = utc_now()

    def replan_payload(self, payload: dict[str, Any], *, reason: str) -> None:
        if self.lifecycle_state not in {LifecycleState.DRAFT, LifecycleState.PLANNED, LifecycleState.WAITING_APPROVAL}:
            raise ValueError("approved or dispatched actions cannot be replanned in place")
        self.payload = dict(payload)
        self.action_version += 1
        self.active_approval_id = None
        self.metadata = {**self.metadata, "last_replan_reason": reason}
        self.refresh_hash()


@dataclass(frozen=True)
class ApprovalBinding:
    approval_id: str
    governance_action_id: str
    approved_action_version: int
    approved_action_hash: str
    approval_scope: str
    decision: ApprovalDecision
    approver_type: ActorType
    approver_id: str
    approved_at: datetime
    expires_at: datetime | None = None
    policy_reference: str | None = None
    evidence_reference: str | None = None
    revoked_at: datetime | None = None
    superseded_by: str | None = None

    @property
    def is_approved(self) -> bool:
        return self.decision == ApprovalDecision.APPROVED and self.revoked_at is None and self.superseded_by is None

    def is_expired(self, now: datetime | None = None) -> bool:
        return bool(self.expires_at and self.expires_at <= (now or utc_now()))


@dataclass(frozen=True)
class DispatchResult:
    dispatch_id: str
    governance_action_id: str
    action_version: int
    action_hash: str
    dispatcher_type: str
    idempotency_key: str
    accepted_at: datetime
    completed_at: datetime
    outcome: str
    effect_count: int
    side_effect_detected: bool
    evidence_reference: str
    result_hash: str
    synthetic: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ObservationRecord:
    observation_id: str
    governance_action_id: str
    dispatch_id: str
    source: str
    observed_at: datetime
    result_reference: str
    effect_count: int
    side_effect_detected: bool
    integrity_hash: str


@dataclass(frozen=True)
class ValidationResult:
    validation_id: str
    governance_action_id: str
    action_version: int
    action_hash: str
    outcome: ValidationOutcome
    checks: tuple[str, ...]
    validator_type: ActorType
    validator_id: str
    validated_at: datetime
    evidence_references: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class CloseoutRecord:
    closeout_id: str
    governance_action_id: str
    final_action_version: int
    final_action_hash: str
    validation_id: str
    disposition: CloseoutDisposition
    summary: str
    closed_by: str
    closed_at: datetime
    evidence_references: tuple[str, ...]
    memory_candidate_reference: str | None = None
    archive_eligible: bool = True


def clone_action(action: GovernanceAction) -> GovernanceAction:
    return replace(action, payload=dict(action.payload), metadata=dict(action.metadata))
