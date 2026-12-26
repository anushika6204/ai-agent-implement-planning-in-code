# Reproducible defect record

**ID:** DEFECT-PLAN-001  
**Fixture:** `examples/invalid_unknown_dependency.json`  
**Defect:** A proposed `ready` step references a dependency named `testz`, which does not exist.  
**Reproduction:** Load the fixture into the `Plan` contract (or reproduce with `replace(build_release_plan(), steps=(replace(plan.steps[2], depends_on=("testz",)),))`) and call `validate()`.  
**Observed / expected:** Validation raises `ContractError("invalid dependency boundary")`; the adapter must not be invoked and no evidence may be emitted.  
**Resolution:** Contract validation runs before state creation or execution. This defect fixture is intentionally invalid and is not used by the successful demo.
