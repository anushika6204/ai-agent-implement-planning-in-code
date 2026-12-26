"""Typed contracts. A Plan is a proposal; only Evidence can verify an outcome."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

class ContractError(ValueError): pass

class StepStatus(str, Enum):
    PENDING = "pending"
    BLOCKED = "blocked"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    UNRESOLVED = "unresolved"
    TIMED_OUT = "timed_out"

class RunStatus(str, Enum):
    PROPOSED = "proposed"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"
    PARTIAL = "partial"
    UNRESOLVED = "unresolved"
    TIMED_OUT = "timed_out"

@dataclass(frozen=True)
class Budget:
    max_attempts: int = 1
    max_tool_calls: int = 3
    max_output_chars: int = 2000
    max_cost_units: float = 1.0
    timeout_seconds: float = 2.0
    def validate(self) -> None:
        if self.max_attempts < 1 or self.max_tool_calls < 0 or self.max_output_chars < 1 or self.max_cost_units < 0 or self.timeout_seconds <= 0:
            raise ContractError("budget values are outside permitted bounds")

@dataclass(frozen=True)
class PlanStep:
    step_id: str
    description: str
    owner: str
    depends_on: tuple[str, ...]
    input_contract: dict[str, str]
    output_contract: dict[str, str]
    budget: Budget
    validation: str
    protected: bool = False

@dataclass(frozen=True)
class Plan:
    goal: str
    correlation_id: str
    revision: int
    created_at: str
    steps: tuple[PlanStep, ...]
    status: RunStatus = RunStatus.PROPOSED
    metadata: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if not self.goal.strip() or not self.correlation_id.strip() or self.revision < 1 or not self.steps:
            raise ContractError("goal, correlation_id, positive revision and steps are required")
        ids = [s.step_id for s in self.steps]
        if len(ids) != len(set(ids)):
            raise ContractError("duplicate step id")
        known: set[str] = set()
        for step in self.steps:
            if not all((step.step_id, step.description, step.owner, step.validation)):
                raise ContractError("step required field missing")
            if step.step_id in step.depends_on or not set(step.depends_on) <= set(ids):
                raise ContractError("invalid dependency boundary")
            if not set(step.depends_on) <= known:
                raise ContractError("steps must be topologically ordered")
            if not step.input_contract or not step.output_contract:
                raise ContractError("input and output contracts are required")
            step.budget.validate()
            known.add(step.step_id)

@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    correlation_id: str
    step_id: str
    source: str
    result: str
    verified: bool
    independent: bool
    observed_at: str
    redacted: bool = True

@dataclass
class StepRecord:
    step_id: str
    status: StepStatus = StepStatus.PENDING
    attempts: int = 0
    evidence_ids: list[str] = field(default_factory=list)
    error_code: str | None = None

@dataclass
class RunState:
    correlation_id: str
    plan_revision: int
    records: dict[str, StepRecord]
    status: RunStatus = RunStatus.PROPOSED
    tool_calls: int = 0
    cost_units: float = 0.0
    output_chars: int = 0
    events: list[dict[str, Any]] = field(default_factory=list)
    def transition(self, step_id: str, status: StepStatus, *, error_code: str | None = None) -> None:
        current = self.records[step_id].status
        allowed = {
            StepStatus.PENDING: {StepStatus.BLOCKED, StepStatus.RUNNING, StepStatus.UNRESOLVED},
            StepStatus.BLOCKED: {StepStatus.PENDING, StepStatus.UNRESOLVED},
            StepStatus.RUNNING: {StepStatus.COMPLETED, StepStatus.FAILED, StepStatus.TIMED_OUT, StepStatus.UNRESOLVED},
            StepStatus.FAILED: {StepStatus.PENDING, StepStatus.UNRESOLVED},
            StepStatus.TIMED_OUT: {StepStatus.PENDING, StepStatus.UNRESOLVED},
            StepStatus.UNRESOLVED: {StepStatus.PENDING},
            StepStatus.COMPLETED: set(),
        }
        if status not in allowed[current]:
            raise ContractError(f"illegal transition: {current.value} -> {status.value}")
        self.records[step_id].status = status
        self.records[step_id].error_code = error_code
        self.events.append({"event": "step_transition", "step_id": step_id, "from": current.value, "to": status.value, "error_code": error_code})
