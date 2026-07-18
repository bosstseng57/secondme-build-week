# Engine Release Train

Date: 2026-07-19

This release train prevents engine versions from drifting into ambiguous production behavior.

| Version | Engine Maturity | Gate | Production Control |
|---|---:|---|---|
| v0.1 | E1 | Architecture Acceptance | No |
| v0.2 | E2 | Observe-only Gate | No |
| v0.3 | E3 | Shadow Gate | No |
| v0.4 | E4 | Enforcement Gate | Controlled only |
| v1.0 | E5 | Production Acceptance | Yes |

## Interpretation

If an engine is labeled `v0.3`, it must be a production shadow engine. It must not directly control production.

If an engine is labeled `v0.4`, it may enforce only inside explicitly approved controlled boundaries.

If an engine is labeled `v1.0`, it has passed production acceptance and can be considered production stable.

## Current Release

Governance Lifecycle Engine:

- Version: v0.1
- Engine Maturity: E1
- Gate: Architecture Acceptance
- Status: frozen
- Production Control: No

