# Engine Contract

Date: 2026-07-19

## Engine Boundary

An engine owns:

- Domain model
- State truth
- Validation rules
- Transition rules
- Domain exceptions
- Domain event contract
- Deterministic test fixtures

An engine never owns:

- UI
- Router
- HTTP transport
- Scheduler
- Worker orchestration
- External connector
- Runtime policy
- Production credential handling
- Production deployment control

## Anti-God-Service Rule

An engine must not absorb transport, persistence, scheduling, runtime enforcement, or UI responsibilities.

If an integration needs API, DB, scheduler, worker, Agent Bus, or external connector behavior, it must be implemented as an integration layer outside the engine and pass the correct release gate.

## Governance Lifecycle Engine v0.1 Contract

The v0.1 engine owns the `GovernanceAction` aggregate lifecycle and no-op validation semantics only. It does not own production persistence, UI, router, scheduler, Agent Bus execution, or runtime enforcement.

