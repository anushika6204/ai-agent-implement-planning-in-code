"""Integration tests for the deployed Flask interface."""
import pytest
from app import app

@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client

def test_home_contains_all_five_navigation_tabs(client):
    response = client.get("/")
    assert response.status_code == 200
    for tab in (b"Overview", b"Planner", b"Scenarios", b"Evidence &amp; Traces", b"Reports"):
        assert tab in response.data

def test_health_endpoint(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"

def test_reports_endpoint_lists_markdown_reports(client):
    response = client.get("/api/reports")
    assert response.status_code == 200
    assert isinstance(response.get_json()["reports"], list)

@pytest.mark.parametrize(
    ("scenario", "expected_run", "expected_tests", "expected_ready"),
    [
        ("success", "completed", "completed", "completed"),
        ("tests-fail", "failed", "failed", "blocked"),
        ("tests-timeout", "timed_out", "timed_out", "blocked"),
        ("tests-unresolved", "unresolved", "unresolved", "blocked"),
    ],
)
def test_scenario_execution_and_readiness_gate(client, scenario, expected_run, expected_tests, expected_ready):
    response = client.post("/api/run", json={"scenario": scenario})
    assert response.status_code == 200
    result = response.get_json()
    assert result["run_status"] == expected_run
    assert result["steps"]["tests"]["status"] == expected_tests
    assert result["steps"]["ready"]["status"] == expected_ready
    assert result["correlation_id"]
    assert "metrics" in result
    assert isinstance(result["evidence"], list)

def test_unknown_scenario_is_rejected(client):
    response = client.post("/api/run", json={"scenario": "deploy-production"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Unsupported scenario"

def test_report_content_route_rejects_path_traversal(client):
    response = client.get("/api/reports/../../app.py")
    assert response.status_code in (404, 308)
