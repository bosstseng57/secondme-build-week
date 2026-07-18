"""Domain exceptions for Governance Lifecycle Engine v0.1."""

from __future__ import annotations


class GovernanceLifecycleError(ValueError):
    """Base domain error."""


class InvalidTransitionError(GovernanceLifecycleError):
    """Raised when a lifecycle transition is not allowed."""


class ApprovalBindingError(GovernanceLifecycleError):
    """Raised when an approval is missing, invalid, expired, or hash mismatched."""


class IdempotencyError(GovernanceLifecycleError):
    """Raised when an idempotency key is reused for a different action."""


class ImmutableArchiveError(GovernanceLifecycleError):
    """Raised when archived lifecycle state would be mutated."""


class ReplayIntegrityError(GovernanceLifecycleError):
    """Raised when transition history cannot replay to current aggregate state."""
