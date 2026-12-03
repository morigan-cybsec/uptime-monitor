from importlib.metadata import version

from fastapi.testclient import TestClient

from uptime_monitor.app import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_reports_installed_version():
    response = client.get("/health")
    assert response.json()["version"] == version("uptime-monitor")