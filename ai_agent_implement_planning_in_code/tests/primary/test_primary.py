from implement_planning_in_code.core import PlanningEngine, build_release_plan, DeterministicAdapter
from implement_planning_in_code.contract import StepStatus, RunStatus

def test_normal_path_completes_and_readiness_has_independent_evidence():
    engine=PlanningEngine(); plan,state,evidence=engine.run(build_release_plan("normal-001"))
    assert state.status == RunStatus.COMPLETED
    assert all(r.status == StepStatus.COMPLETED for r in state.records.values())
    assert state.records["ready"].evidence_ids
    assert all(e.independent and e.verified and e.redacted for e in evidence)

def test_readiness_blocked_when_tests_fail():
    engine=PlanningEngine(adapter=DeterministicAdapter({"tests":"fail"}))
    _,state,_=engine.run(build_release_plan("blocked-001"))
    assert state.records["tests"].status == StepStatus.FAILED
    assert state.records["ready"].status == StepStatus.BLOCKED
    assert state.status == RunStatus.FAILED

def test_readiness_blocked_when_tests_unresolved():
    engine=PlanningEngine(adapter=DeterministicAdapter({"tests":"unresolved"}))
    _,state,_=engine.run(build_release_plan("unresolved-001"))
    assert state.records["ready"].status == StepStatus.BLOCKED
    assert state.status == RunStatus.UNRESOLVED
