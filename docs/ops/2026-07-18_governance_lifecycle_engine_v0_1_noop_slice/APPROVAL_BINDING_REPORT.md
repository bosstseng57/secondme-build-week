# Approval Binding Report

ApprovalBinding captures:

- `approval_id`
- `governance_action_id`
- `approved_action_version`
- `approved_action_hash`
- `approval_scope`
- `decision`
- `approver_type`
- `approver_id`
- `approved_at`
- `expires_at`
- `policy_reference`
- `evidence_reference`
- `revoked_at`
- `superseded_by`

Dispatch validation rejects missing, rejected, expired, revoked, superseded, wrong-action, wrong-version, and wrong-hash approvals.

Replay protection is provided by binding every dispatch to the approved action snapshot and by idempotency-key checks in the no-op dispatcher/repository.

