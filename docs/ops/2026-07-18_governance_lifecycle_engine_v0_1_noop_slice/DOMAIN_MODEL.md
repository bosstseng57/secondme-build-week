# Domain Model

## GovernanceAction

The aggregate includes:

`governance_action_id`, `action_type`, `tenant_scope`, `subject_type`, `subject_id`, `title`, `intent`, `payload`, `payload_schema_version`, `action_version`, `action_hash`, `lifecycle_state`, `risk_reference`, `trust_reference`, `approval_requirement`, `active_approval_id`, `dispatch_id`, `validation_id`, `closeout_id`, `correlation_id`, `causation_id`, `created_by`, `created_at`, `updated_at`, `metadata`.

## Related Records

- `ApprovalBinding`: binds approval to action id, version, and hash.
- `DispatchResult`: deterministic no-op execution result.
- `ObservationRecord`: links dispatcher evidence to observed result.
- `ValidationResult`: pass/fail/inconclusive verification.
- `CloseoutRecord`: final disposition and memory candidate reference.
- `TransitionRecord`: append-only lifecycle transition evidence.

