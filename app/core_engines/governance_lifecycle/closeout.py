"""Closeout helpers for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from .enums import ActorType, CloseoutDisposition, LifecycleState, ValidationOutcome
from .exceptions import InvalidTransitionError
from .models import CloseoutRecord, GovernanceAction, new_id, utc_now
from .repository import InMemoryGovernanceLifecycleRepository
from .transitions import transition


def close_action(
    repo: InMemoryGovernanceLifecycleRepository,
    action: GovernanceAction,
    *,
    closed_by: str,
    summary: str,
    memory_candidate_reference: str | None = None,
) -> CloseoutRecord:
    validation = repo.get_validation(action.validation_id)
    if validation is None:
        raise InvalidTransitionError("closeout requires validation")
    if validation.outcome == ValidationOutcome.PASS:
        disposition = CloseoutDisposition.COMPLETED
    elif validation.outcome == ValidationOutcome.FAIL:
        disposition = CloseoutDisposition.CLOSED_FAILED
    else:
        disposition = CloseoutDisposition.CLOSED_INCONCLUSIVE
    closeout = CloseoutRecord(
        closeout_id=new_id("close"),
        governance_action_id=action.governance_action_id,
        final_action_version=action.action_version,
        final_action_hash=action.action_hash,
        validation_id=validation.validation_id,
        disposition=disposition,
        summary=summary,
        closed_by=closed_by,
        closed_at=utc_now(),
        evidence_references=validation.evidence_references,
        memory_candidate_reference=memory_candidate_reference,
        archive_eligible=True,
    )
    repo.save_closeout(closeout)
    action.closeout_id = closeout.closeout_id
    rec = transition(
        action,
        LifecycleState.CLOSED,
        actor_type=ActorType.HUMAN,
        actor_id=closed_by,
        reason=summary,
        closeout_present=True,
        validation_outcome=validation.outcome,
        evidence_references=closeout.evidence_references,
        metadata={"disposition": disposition.value},
    )
    repo.append_transition(action, rec)
    return closeout


def archive_action(
    repo: InMemoryGovernanceLifecycleRepository,
    action: GovernanceAction,
    *,
    actor_id: str = "archive-service",
) -> None:
    rec = transition(
        action,
        LifecycleState.ARCHIVED,
        actor_type=ActorType.SYSTEM,
        actor_id=actor_id,
        reason="Governance action archived as read-only lifecycle record.",
    )
    repo.append_transition(action, rec)
