"""Canonical action hashing for Governance Lifecycle Engine v0.1."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def action_hash_payload(
    *,
    action_type: str,
    intent: str,
    payload: dict[str, Any],
    tenant_scope: str | None,
    subject_type: str | None,
    subject_id: str | None,
    payload_schema_version: str,
) -> dict[str, Any]:
    return {
        "action_type": action_type,
        "intent": intent,
        "payload": payload,
        "payload_schema_version": payload_schema_version,
        "subject_id": subject_id,
        "subject_type": subject_type,
        "tenant_scope": tenant_scope,
    }


def compute_action_hash(
    *,
    action_type: str,
    intent: str,
    payload: dict[str, Any],
    tenant_scope: str | None,
    subject_type: str | None,
    subject_id: str | None,
    payload_schema_version: str,
) -> str:
    body = canonical_json(
        action_hash_payload(
            action_type=action_type,
            intent=intent,
            payload=payload,
            tenant_scope=tenant_scope,
            subject_type=subject_type,
            subject_id=subject_id,
            payload_schema_version=payload_schema_version,
        )
    )
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def compute_result_hash(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
