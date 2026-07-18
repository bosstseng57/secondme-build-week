"""Enumerations for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

from enum import Enum


class LifecycleState(str, Enum):
    DRAFT = "draft"
    PLANNED = "planned"
    WAITING_APPROVAL = "waiting_approval"
    APPROVED = "approved"
    DISPATCHED = "dispatched"
    OBSERVED = "observed"
    VALIDATED = "validated"
    CLOSED = "closed"
    ARCHIVED = "archived"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    REJECTED = "rejected"
    FAILED = "failed"


class ApprovalDecision(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class ValidationOutcome(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    INCONCLUSIVE = "inconclusive"


class CloseoutDisposition(str, Enum):
    COMPLETED = "completed"
    CLOSED_FAILED = "closed_failed"
    CLOSED_INCONCLUSIVE = "closed_inconclusive"
    CANCELLED = "cancelled"


class ActorType(str, Enum):
    HUMAN = "human"
    AGENT = "agent"
    SYSTEM = "system"
    ADAPTER = "adapter"
