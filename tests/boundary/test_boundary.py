import pytest
from dataclasses import replace
from implement_planning_in_code.core import PlanningEngine, build_release_plan, DeterministicAdapter
from implement_planning_in_code.policy import Actor, Policy, PolicyDenied, BudgetExceeded
from implement_planning_in_code.contract import ContractError, RunStatus
from implement_planning_in_code.state import new_state
from implement_planning_in_code.evidence import make_evidence, evidence_is_sufficient

def test_unauthorized_actor_denied_before_any_adapter_execution():
    class SpyAdapter:
        def __init__(self): self.calls = []
        def execute(self, step):
            self.calls.append(step.step_id)
            return "synthetic result"

    adapter = SpyAdapter()
    engine=PlanningEngine(adapter=adapter); actor=Actor("guest",frozenset())
    with pytest.raises(PolicyDenied): engine.run(build_release_plan("deny-001"),actor)
    assert adapter.calls == []
    assert engine.evidence == []

def test_protected_readiness_requires_explicit_scope_and_is_not_invoked():
    class SpyAdapter:
        def __init__(self): self.calls = []
        def execute(self, step):
            self.calls.append(step.step_id)
            return "synthetic result"

    adapter = SpyAdapter()
    actor=Actor("operator",frozenset({"plan:execute"}))
    engine=PlanningEngine(adapter=adapter); _,state,_=engine.run(build_release_plan("scope-001"),actor)
    assert state.records["ready"].status.value == "blocked"
    assert "ready" not in adapter.calls
    assert not state.records["ready"].evidence_ids

def test_stale_state_rejected():
    p=build_release_plan("stale-001"); s=new_state(p)
    with pytest.raises(ContractError): PlanningEngine().run(replace(p,revision=2),state=s)

def test_duplicate_evidence_is_not_accepted_as_plan_proof():
    ev=make_evidence("c","tests","generated",source="generated-plan")
    assert not evidence_is_sufficient(ev,"c","tests")

def test_over_budget_plan_rejected():
    p=build_release_plan("budget-001"); policy=Policy(max_steps=2)
    with pytest.raises(BudgetExceeded): PlanningEngine(policy=policy).run(p)

def test_tool_call_budget_stops_execution_explicitly():
    policy=Policy(max_tool_calls=1)
    _,state,_=PlanningEngine(policy=policy).run(build_release_plan("toolcap-001"))
    assert state.status == RunStatus.UNRESOLVED
    assert state.tool_calls == 1

def test_evidence_must_match_correlation_and_step():
    ev=make_evidence("other","tests","pass")
    assert not evidence_is_sufficient(ev,"expected","tests")

def test_output_limit_stops_execution():
    p=build_release_plan("outputcap-001"); steps=tuple(replace(s,budget=replace(s.budget,max_output_chars=1)) for s in p.steps); p=replace(p,steps=steps)
    _,state,_=PlanningEngine().run(p)
    assert state.status == RunStatus.UNRESOLVED

def test_per_step_time_budget_is_enforced():
    import time
    class SlowAdapter:
        def execute(self, step):
            time.sleep(0.01)
            return "late result"
    p=build_release_plan("timecap-001")
    p=replace(p, steps=(replace(p.steps[0], budget=replace(p.steps[0].budget, timeout_seconds=0.001)), *p.steps[1:]))
    _,state,_=PlanningEngine(adapter=SlowAdapter()).run(p)
    assert state.records["docs"].status.value == "timed_out"
    assert state.status == RunStatus.TIMED_OUT
