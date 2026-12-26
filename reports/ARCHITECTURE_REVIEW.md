# Architecture and critical conceptual review

## Concept boundary
Planning decomposes a goal into a finite, ordered proposal. It does not prove that work happened, that tests passed, or that a release is safe. `Plan` and `PlanStep` describe intent; only separately created `Evidence` with matching correlation/step provenance, independent source, verified flag, and redaction can support a completed state.

## Components and execution
- `contract.py`: immutable typed plan/step/budget/evidence contracts and legal state transitions.
- `policy.py`: application-level role, scope, step, revision, tool-call, output, cost, turn and retry limits.
- `core.py`: deterministic goal decomposition and gated execution using a synthetic adapter.
- `state.py`: fresh state and stale revision/correlation checks.
- `evidence.py`: independent evidence provenance and privacy-safe evidence fields.
- `recovery.py`: explicit operator-oriented next action; no silent retry.

The trust boundary is `PlanningEngine.run` plus `Policy.authorize` and `Plan.validate`, before the adapter is called. Invalid contracts are rejected before execution; protected readiness requires the explicit `release:readiness` scope. The readiness step depends on `tests`, and dependencies are considered satisfied only when their state is completed using accepted evidence.

## Invariants
1. Readiness cannot run unless the test step is completed with independently verified evidence.
2. A completed step is terminal and cannot be reopened in-place.
3. Generated plan content is never accepted as its own evidence.
4. Every dependency exists and appears earlier in the topological plan order.
5. Rejected authorization or validation cannot cause a protected adapter action.

## Failure modes and outcomes
Malformed contracts, unauthorized actors, stale state, duplicate IDs, missing dependencies, over-budget plans, output-limit exhaustion, adapter failure, timeout, unresolved adapter output, and insufficient provenance are explicit rejection or terminal outcomes. `blocked`, `failed`, `timed_out`, `unresolved`, `partial`, and `completed` are not conflated. Recovery recommends operator review for failure/timeout and dependency/input correction for blocked/unresolved states.

## Unsafe tempting design
A tempting shortcut is to mark `tests` complete because the planner generated a statement such as “tests passed.” That is self-confirmation: generated content is not independent proof. The evidence validator rejects `source="generated-plan"`, and readiness remains blocked until independent test-adapter evidence is accepted.

## Trade-offs and improvement
The implementation uses a deterministic local adapter and standard-library data models so behavior is reproducible without credentials or network dependencies. The implemented improvement is evidence-gated readiness with correlation/step matching and a regression test rejecting self-confirming evidence. The trade-off is that the synthetic adapter demonstrates control flow, not real build/test quality.

## Assumptions, limitations, residual risk
This is a single-process, in-memory assessment reference using synthetic fixtures only. There is no live provider, deployment, real test runner integration, durable database, distributed locking, or cryptographic evidence signature. UUID-based IDs and local timestamps aid traceability but are not tamper-proof. `timeout_seconds` is a declared per-step budget; actual hard interruption of arbitrary synchronous adapter code would require process isolation. Cost units are deterministic accounting units, not currency. Production use would need authenticated identity, durable audit storage, stronger evidence signing, and independently operated validators.
