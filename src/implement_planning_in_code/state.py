"""State construction and stale-state checks."""
from .contract import Plan, RunState, StepRecord, ContractError

def new_state(plan: Plan) -> RunState:
    plan.validate()
    return RunState(plan.correlation_id, plan.revision, {s.step_id: StepRecord(s.step_id) for s in plan.steps})

def assert_current(plan: Plan, state: RunState) -> None:
    if plan.correlation_id != state.correlation_id or plan.revision != state.plan_revision:
        raise ContractError("stale or mismatched state")
