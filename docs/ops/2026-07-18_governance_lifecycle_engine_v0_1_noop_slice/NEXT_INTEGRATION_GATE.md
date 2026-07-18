# Next Integration Gate

Recommended next step: Governance Lifecycle Engine v0.2 Integration Gate.

Do not integrate into production routers, DB tables, schedulers, or Agent Bus until approval is granted.

Gate requirements:

- SSH entrance stable.
- Focused tests pass on Linode.
- Relevant existing governance tests pass.
- OpenAPI before/after unchanged or reviewed.
- No secret/sensitive scan findings beyond policy terms.
- Explicit approval for observe-only shadow integration.

v0.2 should add observe-only bridge points from existing governance events to lifecycle actions without production enforcement.

