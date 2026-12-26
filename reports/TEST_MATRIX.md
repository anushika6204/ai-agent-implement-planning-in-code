# Test matrix

| Requirement | Test evidence | Expected result |
|---|---|---|
| Valid typed contract / required fields | `tests/contract/test_contract.py` | Valid fixture accepted; missing fields rejected |
| Dependencies and ordering | `test_unknown_dependency_rejected`, `test_dependency_must_be_topologically_ordered` | Invalid graph rejected |
| Core successful plan | `tests/primary/test_primary.py` | docs, tests, ready complete |
| Readiness gate | `test_readiness_blocked_when_tests_fail`, `test_readiness_blocked_when_tests_unresolved` | ready remains blocked |
| Authorization | `tests/boundary/test_boundary.py` | Unauthorized action denied before adapter evidence |
| Stale / duplicate / provenance | boundary tests | Stale state and self-confirming evidence rejected |
| Budgets / output cap | boundary tests | Explicit unresolved terminal status |
| Timeout / failure recovery | `tests/recovery/test_recovery.py` | Distinct states and operator-owned recovery |
| Replay / privacy | recovery tests | Completed steps not repeated; traces redacted |

Run `pytest -q` from the repository root. The captured baseline is in `reports/test-results.txt`.
