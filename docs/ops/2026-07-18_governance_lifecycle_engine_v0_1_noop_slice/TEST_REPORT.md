# Test Report

## Prepared Focused Tests

`tests/test_governance_lifecycle_engine_v01.py` covers:

1. aggregate creation
2. valid lifecycle transitions
3. prohibited transitions
4. action hash determinism
5. approval version/hash binding
6. approval expiration/revocation
7. approval replay protection
8. no-op dispatch
9. idempotent replay
10. observation linkage
11. validation pass/fail/inconclusive
12. closeout preconditions
13. archive immutability
14. transition replay
15. history corruption detection
16. compatibility adapter
17. full synthetic lifecycle
18. proof of no external side effect

## Current Results

- Local compileall: passed.
- Local pytest: failed to start because local Python does not have pytest installed.
- Remote focused pytest: blocked by SSH entrance refusing transfer/execution.
- Relevant existing governance tests: blocked by SSH entrance.
- OpenAPI load before/after: blocked by SSH entrance; expected unchanged because no router/API files are added.

