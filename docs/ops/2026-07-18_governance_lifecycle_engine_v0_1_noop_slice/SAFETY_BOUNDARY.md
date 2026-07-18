# Safety Boundary

Confirmed boundaries for this slice:

- No production database schema change.
- No migration.
- No production business data write.
- No runtime enforcement enabled.
- No Agent Bus dispatch.
- No payment, refund, or reconciliation call.
- No email.
- No Cloudflare, Host Defense connector, systemd, Nginx, SSH, or firewall change.
- No UI refactor.
- No production API route.
- No external side effect.

Synthetic fixture uses demo-only identifiers and explicitly sets:

- `synthetic_data = true`
- `demo_only = true`
- `production_action = false`
- `external_side_effects_allowed = false`

