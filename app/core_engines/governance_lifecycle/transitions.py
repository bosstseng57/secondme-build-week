"""Lifecycle transition validation."""

from __future__ import annotations

from .enums import ActorType, LifecycleState, ValidationOutcome
from .exceptions import ImmutableArchiveError, InvalidTransitionError
from .models import GovernanceAction, TransitionRecord, new_id, utc_now

TERMINAL_STATES = {
    LifecycleState.ARCHIVED,
    LifecycleState.CANCELLED,
    LifecycleState.EXPIRED,
    LifecycleState.REJECTED,
    LifecycleState.FAILED,
}

ALLOWED_TRANSITIONS: dict[LifecycleState, set[LifecycleState]] = {
    LifecycleState.DRAFT: {LifecycleState.PLANNED, LifecycleState.CANCELLED},
    LifecycleState.PLANNED: {LifecycleState.WAITING_APPROVAL, LifecycleState.CANCELLED, LifecycleState.EXPIRED},
    LifecycleState.WAITING_APPROVAL: {LifecycleState.APPROVED, LifecycleState.REJECTED, LifecycleState.CANCELLED, LifecycleState.EXPIRED},
    LifecycleState.APPROVED: {LifecycleState.DISPATCHED, LifecycleState.EXPIRED, LifecycleState.CANCELLED},
    LifecycleState.DISPATCHED: {LifecycleState.OBSERVED, LifecycleState.FAILED},
    LifecycleState.OBSERVED: {LifecycleState.VALIDATED, LifecycleState.FAILED},
    LifecycleState.VALIDATED: {LifecycleState.CLOSED, LifecycleState.FAILED},
    LifecycleState.CLOSED: {LifecycleState.ARCHIVED},
    LifecycleState.ARCHIVED: set(),
    LifecycleState.CANCELLED: set(),
    LifecycleState.EXPIRED: set(),
    LifecycleState.REJECTED: set(),
    LifecycleState.FAILED: set(),
}


def validate_transition(
    action: GovernanceAction,
    target_state: LifecycleState,
    *,
    approval_present: bool = False,
    dispatch_present: bool = False,
    observation_present: bool = False,
    validation_present: bool = False,
    closeout_present: bool = False,
    validation_outcome: ValidationOutcome | None = None,
) -> None:
    current = action.lifecycle_state
    if current == LifecycleState.ARCHIVED:
        raise ImmutableArchiveError("archived governance actions are immutable")
    if current in TERMINAL_STATES:
        raise InvalidTransitionError(f"terminal state {current.value} cannot transition")
    if target_state not in ALLOWED_TRANSITIONS.get(current, set()):
        raise InvalidTransitionError(f"{current.value} cannot transition to {target_state.value}")
    if target_state == LifecycleState.APPROVED and not approval_present:
        raise InvalidTransitionError("approval binding is required before approved")
    if target_state == LifecycleState.DISPATCHED and not dispatch_present:
        raise InvalidTransitionError("dispatch result is required before dispatched")
    if target_state == LifecycleState.OBSERVED and not observation_present:
        raise InvalidTransitionError("observation is required before observed")
    if target_state == LifecycleState.VALIDATED and not validation_present:
        raise InvalidTransitionError("validation result is required before validated")
    if target_state == LifecycleState.CLOSED and not closeout_present:
        raise InvalidTransitionError("closeout record is required before closed")
    if target_state == LifecycleState.CLOSED and validation_outcome is None:
        raise InvalidTransitionError("closeout requires validation outcome")


def transition(
    action: GovernanceAction,
    target_state: LifecycleState,
    *,
    actor_type: ActorType,
    actor_id: str,
    reason: str,
    approval_present: bool = False,
    dispatch_present: bool = False,
    observation_present: bool = False,
    validation_present: bool = False,
    closeout_present: bool = False,
    validation_outcome: ValidationOutcome | None = None,
    evidence_references: tuple[str, ...] = (),
    metadata: dict | None = None,
) -> TransitionRecord:
    validate_transition(
        action,
        target_state,
        approval_present=approval_present,
        dispatch_present=dispatch_present,
        observation_present=observation_present,
        validation_present=validation_present,
        closeout_present=closeout_present,
        validation_outcome=validation_outcome,
    )
    record = TransitionRecord(
        transition_id=new_id("tr"),
        governance_action_id=action.governance_action_id,
        from_state=action.lifecycle_state,
        to_state=target_state,
        action_version=action.action_version,
        action_hash=action.action_hash,
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        occurred_at=utc_now(),
        correlation_id=action.correlation_id,
        causation_id=action.causation_id,
        evidence_references=evidence_references,
        metadata=dict(metadata or {}),
    )
    action.lifecycle_state = target_state
    action.updated_at = record.occurred_at
    return record
