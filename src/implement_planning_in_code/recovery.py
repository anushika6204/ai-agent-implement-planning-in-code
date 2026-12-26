"""Explicit safe recovery decisions."""
from .contract import RunState, StepStatus

def recovery_action(state: RunState, step_id: str) -> str:
    status = state.records[step_id].status
    if status in (StepStatus.FAILED, StepStatus.TIMED_OUT): return "operator_review_then_retry_within_budget"
    if status in (StepStatus.BLOCKED, StepStatus.UNRESOLVED): return "resolve_dependency_or_input_before_retry"
    if status == StepStatus.COMPLETED: return "no_action"
    return "continue_only_if_authorized_and_within_budget"
