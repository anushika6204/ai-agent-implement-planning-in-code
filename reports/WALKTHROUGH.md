# Short implementation walkthrough

1. Start with the release goal. `build_release_plan()` decomposes it into `docs`, `tests`, and `ready`, with owners, input/output contracts, dependencies, budgets, and validation rules.
2. `PlanningEngine.run()` validates the plan and current state, checks actor role/scope, and then executes only steps whose dependencies are completed.
3. The synthetic adapter returns deterministic results. `evidence.py` creates separate evidence records; the evidence validator checks source, verification, independence, redaction, correlation ID, and step ID.
4. The `ready` step depends on `tests`. If tests fail, time out, or remain unresolved, readiness stays blocked and the trace records the terminal outcome.
5. Run `pytest -q` to reproduce the 24 automated checks. Inspect `traces/normal_success.json` and the failure traces to follow decisions, state transitions, evidence IDs, and execution metrics.
6. Operational consequence: this design prevents a planner's own generated claim from authorizing readiness. A failed or uncertain test result stops the readiness action and leaves recovery to an operator.
