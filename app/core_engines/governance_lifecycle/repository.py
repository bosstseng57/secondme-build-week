"""In-memory repository for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from copy import deepcopy

from .enums import LifecycleState
from .exceptions import IdempotencyError, ReplayIntegrityError
from .models import (
    ApprovalBinding,
    CloseoutRecord,
    DispatchResult,
    GovernanceAction,
    ObservationRecord,
    TransitionRecord,
    ValidationResult,
    clone_action,
)


class InMemoryGovernanceLifecycleRepository:
    """Isolated test repository. It never writes production DB state."""

    def __init__(self) -> None:
        self.actions: dict[str, GovernanceAction] = {}
        self.transitions: dict[str, list[TransitionRecord]] = {}
        self.approvals: dict[str, ApprovalBinding] = {}
        self.dispatches: dict[str, DispatchResult] = {}
        self.dispatch_idempotency: dict[str, str] = {}
        self.observations: dict[str, ObservationRecord] = {}
        self.validations: dict[str, ValidationResult] = {}
        self.closeouts: dict[str, CloseoutRecord] = {}

    def create_action(self, action: GovernanceAction) -> GovernanceAction:
        self.actions[action.governance_action_id] = clone_action(action)
        self.transitions.setdefault(action.governance_action_id, [])
        return self.get_action(action.governance_action_id)

    def get_action(self, governance_action_id: str) -> GovernanceAction:
        return clone_action(self.actions[governance_action_id])

    def save_action(self, action: GovernanceAction) -> GovernanceAction:
        self.actions[action.governance_action_id] = clone_action(action)
        return self.get_action(action.governance_action_id)

    def append_transition(self, action: GovernanceAction, record: TransitionRecord) -> None:
        self.transitions.setdefault(action.governance_action_id, []).append(record)
        self.save_action(action)

    def transition_history(self, governance_action_id: str) -> tuple[TransitionRecord, ...]:
        return tuple(self.transitions.get(governance_action_id, ()))

    def save_approval(self, binding: ApprovalBinding) -> None:
        self.approvals[binding.approval_id] = binding

    def get_approval(self, approval_id: str | None) -> ApprovalBinding | None:
        return self.approvals.get(approval_id or "")

    def save_dispatch(self, result: DispatchResult) -> DispatchResult:
        existing_id = self.dispatch_idempotency.get(result.idempotency_key)
        if existing_id:
            existing = self.dispatches[existing_id]
            if (
                existing.governance_action_id != result.governance_action_id
                or existing.action_hash != result.action_hash
            ):
                raise IdempotencyError("idempotency key reused for different action")
            return existing
        self.dispatches[result.dispatch_id] = result
        self.dispatch_idempotency[result.idempotency_key] = result.dispatch_id
        return result

    def find_dispatch_by_idempotency(self, idempotency_key: str) -> DispatchResult | None:
        dispatch_id = self.dispatch_idempotency.get(idempotency_key)
        return self.dispatches.get(dispatch_id) if dispatch_id else None

    def save_observation(self, observation: ObservationRecord) -> None:
        self.observations[observation.observation_id] = observation

    def save_validation(self, validation: ValidationResult) -> None:
        self.validations[validation.validation_id] = validation

    def get_validation(self, validation_id: str | None) -> ValidationResult | None:
        return self.validations.get(validation_id or "")

    def save_closeout(self, closeout: CloseoutRecord) -> None:
        self.closeouts[closeout.closeout_id] = closeout

    def replay_state(self, governance_action_id: str) -> LifecycleState:
        state = LifecycleState.DRAFT
        for record in self.transition_history(governance_action_id):
            if record.from_state != state:
                raise ReplayIntegrityError(
                    f"transition {record.transition_id} expected {state.value}, got {record.from_state.value}"
                )
            state = record.to_state
        current = self.actions[governance_action_id].lifecycle_state
        if state != current:
            raise ReplayIntegrityError(f"replayed {state.value}, current aggregate is {current.value}")
        return state

    def snapshot(self) -> dict:
        return deepcopy(
            {
                "actions": self.actions,
                "transitions": self.transitions,
                "approvals": self.approvals,
                "dispatches": self.dispatches,
                "observations": self.observations,
                "validations": self.validations,
                "closeouts": self.closeouts,
            }
        )
