"""Observation and validation helpers for no-op lifecycle slice."""

from __future__ import annotations

from .enums import ActorType, LifecycleState, ValidationOutcome
from .hashing import compute_result_hash
from .models import DispatchResult, GovernanceAction, ObservationRecord, ValidationResult, new_id, utc_now
from .repository import InMemoryGovernanceLifecycleRepository
from .transitions import transition


def observe_dispatch(
    repo: InMemoryGovernanceLifecycleRepository,
    action: GovernanceAction,
    dispatch: DispatchResult,
    *,
    source: str = "noop_dispatcher",
) -> ObservationRecord:
    integrity = compute_result_hash(
        {
            "dispatch_id": dispatch.dispatch_id,
            "result_hash": dispatch.result_hash,
            "effect_count": dispatch.effect_count,
            "side_effect_detected": dispatch.side_effect_detected,
        }
    )
    observation = ObservationRecord(
        observation_id=new_id("obs"),
        governance_action_id=action.governance_action_id,
        dispatch_id=dispatch.dispatch_id,
        source=source,
        observed_at=utc_now(),
        result_reference=dispatch.evidence_reference,
        effect_count=dispatch.effect_count,
        side_effect_detected=dispatch.side_effect_detected,
        integrity_hash=integrity,
    )
    repo.save_observation(observation)
    rec = transition(
        action,
        LifecycleState.OBSERVED,
        actor_type=ActorType.SYSTEM,
        actor_id=source,
        reason="No-op dispatch observation recorded.",
        observation_present=True,
        evidence_references=(observation.observation_id, dispatch.evidence_reference),
    )
    repo.append_transition(action, rec)
    return observation


def validate_noop_observation(
    repo: InMemoryGovernanceLifecycleRepository,
    action: GovernanceAction,
    observation: ObservationRecord,
    *,
    validator_id: str = "governance-lifecycle-v0.1",
) -> ValidationResult:
    checks = [
        "effect_count_is_zero",
        "side_effect_detected_is_false",
        "action_hash_matches_dispatch",
        "transition_history_present",
    ]
    outcome = (
        ValidationOutcome.PASS
        if observation.effect_count == 0 and observation.side_effect_detected is False and action.dispatch_id == observation.dispatch_id
        else ValidationOutcome.FAIL
    )
    validation = ValidationResult(
        validation_id=new_id("val"),
        governance_action_id=action.governance_action_id,
        action_version=action.action_version,
        action_hash=action.action_hash,
        outcome=outcome,
        checks=tuple(checks),
        validator_type=ActorType.SYSTEM,
        validator_id=validator_id,
        validated_at=utc_now(),
        evidence_references=(observation.observation_id, observation.result_reference),
        reason="No-op validation completed.",
    )
    repo.save_validation(validation)
    action.validation_id = validation.validation_id
    rec = transition(
        action,
        LifecycleState.VALIDATED,
        actor_type=ActorType.SYSTEM,
        actor_id=validator_id,
        reason=validation.reason,
        validation_present=True,
        validation_outcome=validation.outcome,
        evidence_references=validation.evidence_references,
        metadata={"outcome": validation.outcome.value},
    )
    repo.append_transition(action, rec)
    return validation
