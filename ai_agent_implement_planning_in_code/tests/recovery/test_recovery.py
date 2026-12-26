from implement_planning_in_code.core import PlanningEngine, build_release_plan, DeterministicAdapter
from implement_planning_in_code.contract import StepStatus
from implement_planning_in_code.recovery import recovery_action

def test_timeout_has_distinct_state_and_recovery_owner_action():
    _,state,_=PlanningEngine(adapter=DeterministicAdapter({"tests":"timeout"})).run(build_release_plan("timeout-001"))
    assert state.records["tests"].status == StepStatus.TIMED_OUT
    assert recovery_action(state,"tests") == "operator_review_then_retry_within_budget"

def test_failure_recovery_does_not_auto_retry():
    _,state,_=PlanningEngine(adapter=DeterministicAdapter({"tests":"fail"})).run(build_release_plan("retry-001"))
    assert state.records["tests"].attempts == 1
    assert "operator_review" in recovery_action(state,"tests")

def test_replay_of_completed_step_does_not_repeat_tool_call():
    engine=PlanningEngine(); plan,state,_=engine.run(build_release_plan("replay-001")); calls=state.tool_calls
    _,state,_=engine.run(plan,state=state)
    assert state.tool_calls == calls
    assert state.records["ready"].status == StepStatus.COMPLETED

def test_privacy_trace_contains_no_credentials_or_raw_personal_data():
    _,state,evidence=PlanningEngine().run(build_release_plan("privacy-001"))
    serialized=str(state.events)+str(evidence)
    for secret in ("password=", "api_key", "Bearer ", "@gmail.com"):
        assert secret not in serialized
    assert all(e.redacted for e in evidence)
