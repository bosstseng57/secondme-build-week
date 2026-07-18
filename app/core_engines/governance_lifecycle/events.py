"""Domain event envelope specification helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from .enums import ActorType
from .hashing import compute_result_hash
from .models import new_id, utc_now


@dataclass(frozen=True)
class DomainEventEnvelope:
    event_id: str
    event_type: str
    aggregate_type: str
    aggregate_id: str
    actor_type: ActorType
    actor_id: str
    occurred_at: datetime
    correlation_id: str
    causation_id: str | None
    schema_version: str
    payload: dict[str, Any]
    provenance: dict[str, Any] = field(default_factory=dict)
    integrity: dict[str, Any] = field(default_factory=dict)


def make_event(
    *,
    event_type: str,
    aggregate_id: str,
    actor_type: ActorType,
    actor_id: str,
    correlation_id: str,
    payload: dict[str, Any],
    causation_id: str | None = None,
    aggregate_type: str = "governance_action",
    schema_version: str = "1.0",
    provenance: dict[str, Any] | None = None,
) -> DomainEventEnvelope:
    return DomainEventEnvelope(
        event_id=new_id("evt"),
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        actor_type=actor_type,
        actor_id=actor_id,
        occurred_at=utc_now(),
        correlation_id=correlation_id,
        causation_id=causation_id,
        schema_version=schema_version,
        payload=dict(payload),
        provenance=dict(provenance or {"source_system": "secondme"}),
        integrity={"payload_hash": compute_result_hash(payload)},
    )
