from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from app.core_engines.governance_lifecycle.adapters import governance_event_dict_to_action
from app.core_engines.governance_lifecycle.approvals import assert_valid_approval, create_approval_binding
from app.core_engines.governance_lifecycle.closeout import archive_action, close_action
from app.core_engines.governance_lifecycle.dispatcher import NoOpDispatcher
from app.core_engines.governance_lifecycle.enums import (
    ActorType,
    ApprovalDecision,
    CloseoutDisposition,
    LifecycleState,
    ValidationOutcome,
)
from app.core_engines.governance_lifecycle.exceptions import (
    ApprovalBindingError,
    IdempotencyError,
    ImmutableArchiveError,
    InvalidTransitionError,
    ReplayIntegrityError,
)
from app.core_engines.governance_lifecycle.fixtures import duplicate_payment_review_action
from app.core_engines.governance_lifecycle.hashing import compute_action_hash
from app.core_engines.governance_lifecycle.models import TransitionRecord, ValidationResult, new_id, utc_now
from app.core_engines.governance_lifecycle.repository import InMemoryGovernanceLifecycleRepository
from app.core_engines.governance_lifecycle.transitions import transition
from app.core_engines.governance_lifecycle.validation import observe_dispatch, validate_noop_observation


def _repo_with_action():
    repo = InMemoryGovernanceLifecycleRepository()
    action = repo.create_action(duplicate_payment_review_action())
    action.risk_reference = "risk:synthetic:duplicate-payment"
    action.trust_reference = "trust:synthetic:duplicate-payment"
    action.approval_requirement = {"required": True, "policy_reference": "governance_lifecycle_v0.1_noop"}
    return repo, action


def _advance(action, repo, target, *, reason=None, **kwargs):
    rec = transition(
        action,
        target,
        actor_type=kwargs.pop("actor_type", ActorType.SYSTEM),
        actor_id=kwargs.pop("actor_id", "test"),
        reason=reason or f"move to {target.value}",
        **kwargs,
    )
    repo.append_transition(action, rec)
    return rec


def _approve(action, repo):
    approval = create_approval_binding(
        action,
        decision=ApprovalDecision.APPROVED,
        approver_type=ActorType.HUMAN,
        approver_id="demo-approver",
        policy_reference="governance_lifecycle_v0.1_noop",
        evidence_reference="evidence:synthetic-approval",
    )
    repo.save_approval(approval)
    action.active_approval_id = approval.approval_id
    _advance(action, repo, LifecycleState.APPROVED, approval_present=True, actor_type=ActorType.HUMAN, actor_id="demo-approver")
    return approval


def _ready_to_dispatch():
    repo, action = _repo_with_action()
    _advance(action, repo, LifecycleState.PLANNED)
    _advance(action, repo, LifecycleState.WAITING_APPROVAL)
    approval = _approve(action, repo)
    return repo, action, approval


def _full_lifecycle():
    repo, action, approval = _ready_to_dispatch()
    dispatch = NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-buildweek-demo-001", actor_id="noop")
    observation = observe_dispatch(repo, action, dispatch)
    validation = validate_noop_observation(repo, action, observation)
    closeout = close_action(
        repo,
        action,
        closed_by="demo-operator",
        summary="Synthetic duplicate payment review completed with no external effect.",
        memory_candidate_reference="memory_candidate:buildweek-demo-duplicate-payment-001",
    )
    archive_action(repo, action)
    return repo, action, approval, dispatch, observation, validation, closeout


def test_aggregate_creation():
    action = duplicate_payment_review_action()
    assert action.governance_action_id == "ga_buildweek_demo_duplicate_payment_001"
    assert action.lifecycle_state == LifecycleState.DRAFT
    assert action.action_version == 1
    assert action.action_hash
    assert action.payload["external_side_effects_allowed"] is False


def test_valid_lifecycle_transitions():
    repo, action = _repo_with_action()
    _advance(action, repo, LifecycleState.PLANNED)
    _advance(action, repo, LifecycleState.WAITING_APPROVAL)
    _approve(action, repo)
    assert repo.replay_state(action.governance_action_id) == LifecycleState.APPROVED


def test_prohibited_transitions():
    repo, action = _repo_with_action()
    with pytest.raises(InvalidTransitionError):
        _advance(action, repo, LifecycleState.APPROVED, approval_present=True)


def test_action_hash_determinism():
    first = compute_action_hash(
        action_type="duplicate_payment_review",
        intent="review",
        payload={"b": 2, "a": {"y": 2, "x": 1}},
        tenant_scope="demo",
        subject_type="batch",
        subject_id="synthetic",
        payload_schema_version="1.0",
    )
    second = compute_action_hash(
        action_type="duplicate_payment_review",
        intent="review",
        payload={"a": {"x": 1, "y": 2}, "b": 2},
        tenant_scope="demo",
        subject_type="batch",
        subject_id="synthetic",
        payload_schema_version="1.0",
    )
    assert first == second


def test_approval_version_hash_binding():
    repo, action = _repo_with_action()
    _advance(action, repo, LifecycleState.PLANNED)
    _advance(action, repo, LifecycleState.WAITING_APPROVAL)
    approval = create_approval_binding(
        action,
        decision=ApprovalDecision.APPROVED,
        approver_type=ActorType.HUMAN,
        approver_id="demo-approver",
    )
    action.replan_payload({**action.payload, "risk_score": 91}, reason="new synthetic evidence")
    with pytest.raises(ApprovalBindingError):
        assert_valid_approval(action, approval)


def test_approval_expiration_and_revocation():
    repo, action, approval = _ready_to_dispatch()
    expired = replace(approval, expires_at=utc_now() - timedelta(seconds=1))
    revoked = replace(approval, revoked_at=utc_now())
    for candidate in (expired, revoked):
        repo.save_approval(candidate)
        action.active_approval_id = candidate.approval_id
        with pytest.raises(ApprovalBindingError):
            NoOpDispatcher().dispatch(repo, action, idempotency_key=new_id("idem"), actor_id="noop")


def test_approval_replay_protection():
    repo, action, approval = _ready_to_dispatch()
    other = duplicate_payment_review_action()
    other.governance_action_id = "ga_other_synthetic_action"
    other.refresh_hash()
    with pytest.raises(ApprovalBindingError):
        assert_valid_approval(other, approval)


def test_noop_dispatch():
    repo, action, _approval = _ready_to_dispatch()
    dispatch = NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-noop-dispatch", actor_id="noop")
    assert dispatch.dispatcher_type == "no_op"
    assert dispatch.outcome == "no_side_effect"
    assert dispatch.effect_count == 0
    assert dispatch.side_effect_detected is False
    assert action.lifecycle_state == LifecycleState.DISPATCHED


def test_idempotent_replay():
    repo, action, _approval = _ready_to_dispatch()
    dispatcher = NoOpDispatcher()
    first = dispatcher.dispatch(repo, action, idempotency_key="idem-replay", actor_id="noop")
    second = dispatcher.dispatch(repo, action, idempotency_key="idem-replay", actor_id="noop")
    assert second == first
    other = duplicate_payment_review_action()
    other.governance_action_id = "ga_other_idempotency"
    other.refresh_hash()
    with pytest.raises(IdempotencyError):
        dispatcher.dispatch(repo, other, idempotency_key="idem-replay", actor_id="noop")


def test_observation_linkage():
    repo, action, _approval = _ready_to_dispatch()
    dispatch = NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-observe", actor_id="noop")
    observation = observe_dispatch(repo, action, dispatch)
    assert observation.dispatch_id == dispatch.dispatch_id
    assert observation.result_reference == dispatch.evidence_reference
    assert action.lifecycle_state == LifecycleState.OBSERVED


def test_validation_pass_fail_inconclusive():
    repo, action, _approval = _ready_to_dispatch()
    dispatch = NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-validation", actor_id="noop")
    observation = observe_dispatch(repo, action, dispatch)
    passing = validate_noop_observation(repo, action, observation)
    assert passing.outcome == ValidationOutcome.PASS

    repo2, action2, _approval2 = _ready_to_dispatch()
    dispatch2 = NoOpDispatcher().dispatch(repo2, action2, idempotency_key="idem-validation-fail", actor_id="noop")
    bad_observation = replace(observe_dispatch(repo2, action2, dispatch2), effect_count=1)
    repo2.save_observation(bad_observation)
    failed = validate_noop_observation(repo2, action2, bad_observation)
    assert failed.outcome == ValidationOutcome.FAIL

    inconclusive = ValidationResult(
        validation_id="val_inconclusive_demo",
        governance_action_id=action2.governance_action_id,
        action_version=action2.action_version,
        action_hash=action2.action_hash,
        outcome=ValidationOutcome.INCONCLUSIVE,
        checks=("manual_review_required",),
        validator_type=ActorType.SYSTEM,
        validator_id="test",
        validated_at=utc_now(),
        evidence_references=("evidence:manual-review-required",),
        reason="Synthetic inconclusive validation path.",
    )
    assert inconclusive.outcome == ValidationOutcome.INCONCLUSIVE


def test_closeout_preconditions():
    repo, action, _approval = _ready_to_dispatch()
    NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-closeout-precondition", actor_id="noop")
    with pytest.raises(InvalidTransitionError):
        close_action(repo, action, closed_by="demo-operator", summary="Cannot close before validation.")


def test_archive_immutability():
    repo, action, *_rest = _full_lifecycle()
    assert action.lifecycle_state == LifecycleState.ARCHIVED
    with pytest.raises(ImmutableArchiveError):
        _advance(action, repo, LifecycleState.PLANNED)


def test_transition_replay():
    repo, action, *_rest = _full_lifecycle()
    assert repo.replay_state(action.governance_action_id) == LifecycleState.ARCHIVED
    assert [record.to_state.value for record in repo.transition_history(action.governance_action_id)] == [
        "planned",
        "waiting_approval",
        "approved",
        "dispatched",
        "observed",
        "validated",
        "closed",
        "archived",
    ]


def test_history_corruption_detection():
    repo, action = _repo_with_action()
    corrupt = TransitionRecord(
        transition_id="tr_corrupt",
        governance_action_id=action.governance_action_id,
        from_state=LifecycleState.APPROVED,
        to_state=LifecycleState.DISPATCHED,
        action_version=action.action_version,
        action_hash=action.action_hash,
        actor_type=ActorType.SYSTEM,
        actor_id="test",
        reason="corrupt transition",
        occurred_at=utc_now(),
        correlation_id=action.correlation_id,
    )
    repo.transitions[action.governance_action_id].append(corrupt)
    with pytest.raises(ReplayIntegrityError):
        repo.replay_state(action.governance_action_id)


def test_compatibility_adapter():
    action = governance_event_dict_to_action(
        {
            "id": "evt_synthetic_001",
            "event_type": "duplicate_payment_review",
            "business_domain": "finance_demo",
            "entity_type": "payment_batch",
            "entity_id": "synthetic-batch-001",
            "summary": "Synthetic duplicate payment review",
            "risk_score": 86,
            "trust_score": 42,
            "status": "open",
            "source_system": "legacy_governance",
            "evidence_json": {"synthetic_data": True, "business_decision": "hold_for_manual_review"},
        }
    )
    assert action.governance_action_id == "ga_legacy_event_evt_synthetic_001"
    assert action.metadata["adapter"] == "governance_event_dict_to_action"
    assert action.approval_requirement["required"] is True


def test_full_synthetic_lifecycle():
    repo, action, approval, dispatch, observation, validation, closeout = _full_lifecycle()
    assert approval.approved_action_hash == action.action_hash
    assert dispatch.action_hash == action.action_hash
    assert observation.effect_count == 0
    assert validation.outcome == ValidationOutcome.PASS
    assert closeout.disposition == CloseoutDisposition.COMPLETED
    assert closeout.memory_candidate_reference == "memory_candidate:buildweek-demo-duplicate-payment-001"
    assert repo.replay_state(action.governance_action_id) == LifecycleState.ARCHIVED


def test_proof_of_no_external_side_effect():
    repo, action, _approval = _ready_to_dispatch()
    dispatch = NoOpDispatcher().dispatch(repo, action, idempotency_key="idem-no-side-effect", actor_id="noop")
    snapshot = repo.snapshot()
    assert dispatch.effect_count == 0
    assert dispatch.side_effect_detected is False
    assert dispatch.metadata["actual_external_action"] is False
    assert set(snapshot) == {"actions", "transitions", "approvals", "dispatches", "observations", "validations", "closeouts"}
