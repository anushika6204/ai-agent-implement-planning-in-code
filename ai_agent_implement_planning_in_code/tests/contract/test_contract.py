import pytest
from dataclasses import replace
from implement_planning_in_code.core import build_release_plan
from implement_planning_in_code.contract import ContractError, Budget, RunState, StepRecord, StepStatus

def test_valid_fixture_has_required_contracts():
    p=build_release_plan(); p.validate()
    assert all(s.owner and s.input_contract and s.output_contract and s.validation and s.budget for s in p.steps)

def test_missing_goal_rejected():
    with pytest.raises(ContractError): replace(build_release_plan(), goal="").validate()

def test_duplicate_step_id_rejected():
    p=build_release_plan(); bad=replace(p, steps=(p.steps[0],p.steps[1],replace(p.steps[2],step_id="tests")))
    with pytest.raises(ContractError): bad.validate()

def test_unknown_dependency_rejected():
    p=build_release_plan(); bad=replace(p, steps=(replace(p.steps[0],depends_on=("missing",)),*p.steps[1:]))
    with pytest.raises(ContractError): bad.validate()

def test_dependency_must_be_topologically_ordered():
    p=build_release_plan(); bad=replace(p, steps=(replace(p.steps[0],depends_on=("ready",)),*p.steps[1:]))
    with pytest.raises(ContractError): bad.validate()

def test_invalid_budget_rejected():
    with pytest.raises(ContractError): Budget(max_attempts=0).validate()

def test_completed_step_cannot_be_reopened():
    s=RunState("c",1,{"x":StepRecord("x")}); s.transition("x",StepStatus.RUNNING); s.transition("x",StepStatus.COMPLETED)
    with pytest.raises(ContractError): s.transition("x",StepStatus.PENDING)

def test_supplied_json_fixture_contains_release_dependency_contract():
    import json
    from pathlib import Path
    fixture=Path(__file__).resolve().parents[2] / "examples" / "implement_planning_in_code.json"
    data=json.loads(fixture.read_text(encoding="utf-8"))
    steps={step["step_id"]:step for step in data["steps"]}
    assert set(steps) == {"docs", "tests", "ready"}
    assert steps["ready"]["depends_on"] == ["tests"]
    assert all(step["owner"] and step["input_contract"] and step["output_contract"] and step["validation"] for step in data["steps"])
