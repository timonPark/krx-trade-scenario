from fastapi.testclient import TestClient

from krx_trade_scenario.api.app import create_app


def test_health_reports_ok_and_dry_run_default() -> None:
    client: TestClient = TestClient(create_app(), client=("127.0.0.1", 50000))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "dry_run": True}
