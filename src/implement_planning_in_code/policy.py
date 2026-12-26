"""Application-enforced authorization and execution limits."""
from dataclasses import dataclass
from .contract import Plan, PlanStep

class PolicyDenied(PermissionError): pass
class BudgetExceeded(RuntimeError): pass

@dataclass(frozen=True)
class Actor:
    role: str
    scopes: frozenset[str]
    actor_id: str = "synthetic-operator"

@dataclass(frozen=True)
class Policy:
    allowed_roles: tuple[str, ...] = ("planner", "operator")
    allowed_scopes: tuple[str, ...] = ("plan:execute", "release:readiness")
    max_steps: int = 5
    max_revisions: int = 2
    max_tool_calls: int = 6
    max_output_chars: int = 6000
    max_cost_units: float = 3.0
    max_turns: int = 1
    max_retries: int = 1
    def authorize(self, actor: Actor, step: PlanStep) -> None:
        if actor.role not in self.allowed_roles or not set(self.allowed_scopes).intersection(actor.scopes):
            raise PolicyDenied("actor role or scope is not authorized")
        if step.protected and "release:readiness" not in actor.scopes:
            raise PolicyDenied("protected readiness operation requires release:readiness")
    def validate_plan(self, plan: Plan) -> None:
        plan.validate()
        if len(plan.steps) > self.max_steps or plan.revision > self.max_revisions:
            raise BudgetExceeded("plan step or revision cap exceeded")
