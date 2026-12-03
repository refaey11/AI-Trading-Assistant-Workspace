from fastapi.testclient import TestClient

from remote_platform.api import create_app


client = TestClient(create_app())


def test_health_endpoint_returns_only_non_sensitive_service_status():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "api_version": "v1",
        "execution_enabled": False,
    }
    assert "account" not in response.json()
    assert "credentials" not in response.json()


def test_liveness_endpoint_is_available_without_exposing_runtime_details():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_interactive_api_docs_are_disabled_in_initial_surface():
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
