"""No-op dispatcher adapter for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from .approvals import assert_valid_approval
from .enums import ActorType, LifecycleState
from .exceptions import IdempotencyError
from .hashing import compute_result_hash
from .models import DispatchResult, GovernanceAction, new_id, utc_now
from .repository import InMemoryGovernanceLifecycleRepository
from .transitions import transition


class NoOpDispatcher:
    dispatcher_type = "no_op"

    def dispatch(
        self,
        repo: InMemoryGovernanceLifecycleRepository,
        action: GovernanceAction,
        *,
        idempotency_key: str,
        actor_id: str,
    ) -> DispatchResult:
        existing = repo.find_dispatch_by_idempotency(idempotency_key)
        if existing:
            if (
                existing.governance_action_id != action.governance_action_id
                or existing.action_version != action.action_version
                or existing.action_hash != action.action_hash
            ):
                raise IdempotencyError("Idempotency key is already bound to a different action snapshot.")
            return existing

        approval = repo.get_approval(action.active_approval_id)
        assert_valid_approval(action, approval)
        result_body = {
            "governance_action_id": action.governance_action_id,
            "action_version": action.action_version,
            "action_hash": action.action_hash,
            "dispatcher_type": self.dispatcher_type,
            "idempotency_key": idempotency_key,
            "outcome": "no_side_effect",
            "effect_count": 0,
            "side_effect_detected": False,
            "synthetic": True,
        }
        now = utc_now()
        result = DispatchResult(
            dispatch_id=new_id("disp"),
            governance_action_id=action.governance_action_id,
            action_version=action.action_version,
            action_hash=action.action_hash,
            dispatcher_type=self.dispatcher_type,
            idempotency_key=idempotency_key,
            accepted_at=now,
            completed_at=now,
            outcome="no_side_effect",
            effect_count=0,
            side_effect_detected=False,
            evidence_reference=new_id("evidence"),
            result_hash=compute_result_hash(result_body),
            synthetic=True,
            metadata={"actual_external_action": False},
        )
        result = repo.save_dispatch(result)
        action.dispatch_id = result.dispatch_id
        rec = transition(
            action,
            LifecycleState.DISPATCHED,
            actor_type=ActorType.SYSTEM,
            actor_id=actor_id,
            reason="No-op dispatcher accepted action; no external side effects.",
            dispatch_present=True,
            evidence_references=(result.evidence_reference,),
            metadata={"idempotency_key": idempotency_key, "dispatcher_type": self.dispatcher_type},
        )
        repo.append_transition(action, rec)
        return result
