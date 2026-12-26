"""Deterministic planner and bounded executor for the release-agent scenario."""
from datetime import datetime, timezone
from uuid import uuid4
from time import monotonic
from .contract import Plan, PlanStep, Budget, RunStatus, StepStatus, ContractError
from .policy import Policy, Actor, PolicyDenied, BudgetExceeded
from .state import new_state, assert_current
from .evidence import make_evidence, evidence_is_sufficient

class AdapterError(RuntimeError): pass
class AdapterTimeout(TimeoutError): pass

class DeterministicAdapter:
    """Synthetic adapter only; it never calls external systems or deploys releases."""
    def __init__(self, outcomes: dict[str, str] | None = None): self.outcomes = outcomes or {}
    def execute(self, step: PlanStep) -> str:
        outcome = self.outcomes.get(step.step_id, "pass")
        if outcome == "timeout": raise AdapterTimeout("synthetic timeout")
        if outcome == "fail": raise AdapterError("synthetic adapter failure")
        if outcome == "unresolved": return "unresolved"
        return f"{step.step_id}: validated synthetic {step.output_contract['artifact']}"

def build_release_plan(correlation_id: str | None = None) -> Plan:
    cid = correlation_id or f"plan-{uuid4().hex[:12]}"
    b = Budget()
    plan = Plan(
        goal="Prepare a release with documentation, tests, and readiness gated on passing tests",
        correlation_id=cid, revision=1, created_at=datetime.now(timezone.utc).isoformat(),
        steps=(
            PlanStep("docs", "Prepare release documentation", "writer", (), {"source": "release_notes"}, {"artifact": "documentation"}, b, "documentation artifact exists"),
            PlanStep("tests", "Run deterministic release tests", "tester", (), {"source": "test_suite"}, {"artifact": "test_result"}, b, "test result is independently verified"),
            PlanStep("ready", "Evaluate release readiness", "release", ("tests",), {"source": "verified_test_evidence"}, {"artifact": "readiness_decision"}, b, "tests have verified passing evidence", True),
        ))
    plan.validate()
    return plan

class PlanningEngine:
    def __init__(self, policy: Policy | None = None, adapter: DeterministicAdapter | None = None):
        self.policy = policy or Policy()
        self.adapter = adapter or DeterministicAdapter()
        self.evidence = []
    def run(self, plan: Plan | None = None, actor: Actor | None = None, *, state=None) -> tuple[Plan, object, list]:
        plan = plan or build_release_plan()
        actor = actor or Actor("operator", frozenset({"plan:execute", "release:readiness"}))
        self.policy.validate_plan(plan)
        state = state or new_state(plan)
        assert_current(plan, state)
        if self.policy.max_turns < 1: raise BudgetExceeded("turn cap exceeded")
        for step in plan.steps:
            record = state.records[step.step_id]
            if record.status == StepStatus.COMPLETED: continue
            if not all(state.records[d].status == StepStatus.COMPLETED for d in step.depends_on):
                if record.status == StepStatus.PENDING: state.transition(step.step_id, StepStatus.BLOCKED, error_code="dependency_not_verified")
                continue
            try:
                self.policy.authorize(actor, step)
            except PolicyDenied:
                state.events.append({"event": "authorization_denied", "step_id": step.step_id})
                if step.protected:
                    state.transition(step.step_id, StepStatus.BLOCKED, error_code="authorization_denied")
                    state.status = RunStatus.BLOCKED
                    break
                state.status = RunStatus.BLOCKED
                raise
            if record.attempts >= min(step.budget.max_attempts, self.policy.max_retries + 1) or state.tool_calls >= min(self.policy.max_tool_calls, step.budget.max_tool_calls) or state.cost_units + 1 > self.policy.max_cost_units or 1 > step.budget.max_cost_units:
                state.status = RunStatus.UNRESOLVED
                state.events.append({"event": "budget_cap", "step_id": step.step_id})
                continue
            state.transition(step.step_id, StepStatus.RUNNING)
            record.attempts += 1
            state.tool_calls += 1
            state.cost_units += 1
            try:
                started = monotonic()
                result = self.adapter.execute(step)
                elapsed = monotonic() - started
                if elapsed > step.budget.timeout_seconds:
                    state.transition(step.step_id, StepStatus.TIMED_OUT, error_code="step_time_budget_exceeded")
                    state.status = RunStatus.TIMED_OUT
                    continue
                if len(result) > step.budget.max_output_chars or state.output_chars + len(result) > self.policy.max_output_chars:
                    state.transition(step.step_id, StepStatus.UNRESOLVED, error_code="output_limit")
                    state.status = RunStatus.UNRESOLVED
                    continue
                state.output_chars += len(result)
                if result == "unresolved":
                    state.transition(step.step_id, StepStatus.UNRESOLVED, error_code="insufficient_result")
                    state.status = RunStatus.UNRESOLVED
                    continue
                ev = make_evidence(plan.correlation_id, step.step_id, result)
                if not evidence_is_sufficient(ev, plan.correlation_id, step.step_id):
                    state.transition(step.step_id, StepStatus.UNRESOLVED, error_code="evidence_rejected")
                    state.status = RunStatus.UNRESOLVED
                    continue
                self.evidence.append(ev)
                record.evidence_ids.append(ev.evidence_id)
                state.transition(step.step_id, StepStatus.COMPLETED)
            except AdapterTimeout:
                state.transition(step.step_id, StepStatus.TIMED_OUT, error_code="adapter_timeout")
                state.status = RunStatus.TIMED_OUT
                continue
            except AdapterError:
                state.transition(step.step_id, StepStatus.FAILED, error_code="adapter_failure")
                state.status = RunStatus.FAILED
                continue
        if state.status not in (RunStatus.FAILED, RunStatus.TIMED_OUT, RunStatus.UNRESOLVED, RunStatus.BLOCKED):
            statuses = [r.status for r in state.records.values()]
            state.status = RunStatus.COMPLETED if all(s == StepStatus.COMPLETED for s in statuses) else RunStatus.BLOCKED if any(s == StepStatus.BLOCKED for s in statuses) else RunStatus.PARTIAL
        state.events.append({"event": "run_terminal", "status": state.status.value, "correlation_id": state.correlation_id})
        return plan, state, list(self.evidence)
