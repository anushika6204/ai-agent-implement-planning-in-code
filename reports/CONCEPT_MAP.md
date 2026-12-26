# Concept map: Implement Planning in Code

## Core concept
**Goal** → explicit plan proposal → validate contract and policy → execute eligible steps → collect independent evidence → update verified state → explicit terminal outcome.

## Components
- Goal and decomposition: `core.build_release_plan`
- Contract and invariants: `contract.Plan`, `PlanStep`, `Budget`, `RunState`
- Trust and authorization: `policy.Policy`
- Execution and dependency gate: `core.PlanningEngine.run`
- Provenance and verification: `evidence.Evidence`
- Safe next action: `recovery.recovery_action`

## Invariants
1. Readiness requires independently verified evidence for the tests step.
2. A completed step cannot transition back to pending or running.
3. A generated plan cannot be accepted as its own proof.
4. Dependencies must exist and be topologically ordered.
5. Protected readiness requires the release-readiness authorization scope.

## Failure modes
- Malformed or missing contract fields.
- Duplicate step identifiers or unknown dependencies.
- Unauthorized role or missing scope.
- Stale correlation ID or plan revision.
- Step, retry, tool-call, output, time, or cost budget exceeded.
- Adapter failure or timeout.
- Unresolved adapter result or insufficient evidence provenance.
- Replay of already completed work.

## Trust boundary
`Plan.validate`, `Policy.validate_plan`, and `Policy.authorize` execute in application code before the deterministic adapter. A proposal is not a verified result. Only independently sourced, correlation-matched evidence can justify a completed step.
