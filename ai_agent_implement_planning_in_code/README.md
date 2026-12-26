# Implement Planning in Code

A focused Python 3.11+ assessment implementation of goal decomposition into a bounded, ordered, testable plan. It implements the required release scenario: documentation and tests are planned, and readiness is blocked until the test step has independently verified passing evidence.

## Scope

Included: typed contracts, valid and intentionally invalid fixtures, policy enforcement, dependency validation, deterministic execution, explicit terminal states, provenance, privacy-safe traces, budgets, recovery guidance, measurements, tests, defect record, architecture review, and a CLI. The adapter is synthetic: it does not call external services, run a real deployment, or perform consequential release actions. No credentials are needed.

## Windows PowerShell setup

Run these commands from the folder containing `pyproject.toml`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

If script activation is blocked by local PowerShell policy, use `.venv\Scripts\python.exe` directly for the commands below.

## Run the project

```powershell
planning-agent
```

Or without installing the console entry point:

```powershell
python -m implement_planning_in_code.cli
```

Expected: a JSON summary with `status: completed`, a correlation ID, metrics, and a trace at `traces/latest_run.json`. The run plans `docs`, `tests`, then `ready`; `ready` only executes after verified test evidence.

## Exercise failure paths

```powershell
planning-agent --scenario tests-fail --output traces/tests-fail.json
planning-agent --scenario tests-timeout --output traces/tests-timeout.json
planning-agent --scenario tests-unresolved --output traces/tests-unresolved.json
```

Failure scenarios intentionally return a non-zero exit code and write a trace showing the terminal outcome. Readiness remains blocked when tests fail, time out, or are unresolved.

## Run tests

```powershell
pytest -q
```

The test suite covers contract validation, primary success and gating, authorization, stale state, duplicate/self-confirming evidence, budgets, output limits, timeout, recovery, replay, and privacy. See `reports/TEST_MATRIX.md` and `reports/test-results.txt`.

## Project layout

```text
ai_agent_implement_planning_in_code/
├── README.md
├── pyproject.toml
├── requirements.txt
├── src/implement_planning_in_code/
│   ├── contract.py
│   ├── policy.py
│   ├── core.py
│   ├── state.py
│   ├── evidence.py
│   ├── recovery.py
│   └── cli.py
├── policies/default_policy.json
├── examples/implement_planning_in_code.json
├── examples/invalid_unknown_dependency.json
├── traces/
├── reports/
└── tests/{contract,primary,boundary,recovery}/
```

## Trust boundary and invariants

The trust boundary is contract and policy validation in `PlanningEngine.run`, before adapter execution. The core invariants are: readiness requires verified test evidence; completed steps cannot be reopened; a generated plan cannot prove itself; dependencies must exist and be topologically ordered; protected readiness requires explicit authorization. See `reports/ARCHITECTURE_REVIEW.md` for failure modes, assumptions, trade-offs, and residual risks.

## Evidence and measurements

- `traces/`: redacted structured execution records (normal and failure examples).
- `reports/test-results.txt`: captured local pytest output.
- `reports/TEST_MATRIX.md`: requirement-to-test mapping.
- `reports/DEFECT_RECORD.md`: reproducible invalid-dependency fixture and expected rejection.
- Each trace includes correlation ID, step states, events, evidence IDs/provenance, tool-call count, cost units, and output character count.

## Recovery and limitations
No automatic retry occurs after failure or timeout. `recovery_action` identifies operator review or dependency/input correction as the next safe action. State is in-memory and local; there is no live provider, durable database, cryptographic evidence signature, or actual process-level timeout enforcement. The project is an assessment implementation, not a production release system.
