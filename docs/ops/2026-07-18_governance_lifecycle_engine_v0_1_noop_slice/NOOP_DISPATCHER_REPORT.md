# No-op Dispatcher Report

The no-op dispatcher returns a deterministic machine-verifiable dispatch result:

- `dispatcher_type = no_op`
- `outcome = no_side_effect`
- `effect_count = 0`
- `side_effect_detected = false`
- synthetic evidence reference
- deterministic result hash
- idempotency key binding

It does not call Agent Bus, Redis, workers, email, Cloudflare, payment/refund/reconciliation, shell commands, or external connectors.

If the same idempotency key is replayed for the same action snapshot, the existing result is returned. If it is reused for a different action id/version/hash, `IdempotencyError` is raised.

