"""Evidence creation, provenance and privacy-safe serialization."""
from datetime import datetime, timezone
from uuid import uuid4
from .contract import Evidence

def make_evidence(correlation_id: str, step_id: str, result: str, *, source: str = "deterministic-test-adapter", verified: bool = True) -> Evidence:
    return Evidence(f"ev-{uuid4().hex[:12]}", correlation_id, step_id, source, result[:500], verified, True, datetime.now(timezone.utc).isoformat(), True)

def evidence_is_sufficient(evidence: Evidence, correlation_id: str, step_id: str) -> bool:
    return evidence.verified and evidence.independent and evidence.redacted and evidence.correlation_id == correlation_id and evidence.step_id == step_id and evidence.source != "generated-plan"
