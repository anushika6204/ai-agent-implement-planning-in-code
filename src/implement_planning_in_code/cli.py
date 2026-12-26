"""Command-line demonstration and evidence writer."""
import argparse, json
from dataclasses import asdict
from pathlib import Path
from .core import PlanningEngine, build_release_plan, DeterministicAdapter
from .contract import StepStatus

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the deterministic release planning demo")
    parser.add_argument("--scenario", choices=("success", "tests-fail", "tests-timeout", "tests-unresolved"), default="success")
    parser.add_argument("--output", default="traces/latest_run.json")
    args = parser.parse_args()
    outcomes = {"tests": {"tests-fail":"fail", "tests-timeout":"timeout", "tests-unresolved":"unresolved"}.get(args.scenario, "pass")}
    engine = PlanningEngine(adapter=DeterministicAdapter(outcomes))
    plan, state, evidence = engine.run(build_release_plan())
    payload = {"correlation_id": state.correlation_id, "plan_status": plan.status.value, "run_status": state.status.value,
      "steps": {k: {"status":v.status.value,"attempts":v.attempts,"evidence_ids":v.evidence_ids,"error_code":v.error_code} for k,v in state.records.items()},
      "events": state.events, "evidence": [asdict(e) for e in evidence],
      "metrics": {"tool_calls":state.tool_calls,"cost_units":state.cost_units,"output_chars":state.output_chars}}
    path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"correlation_id":state.correlation_id,"status":state.status.value,"trace":str(path),"metrics":payload["metrics"]}, indent=2))
    if state.status.value != "completed": raise SystemExit(1)

if __name__ == "__main__": main()
