from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from starlette.websockets import WebSocketDisconnect

from krx_trade_scenario.api.access import is_allowed_client
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.config import get_settings


def get_health_from(address: str) -> int:
    client: TestClient = TestClient(create_app(), client=(address, 50000))
    return client.get("/api/health").status_code


@pytest.mark.parametrize(
    "address",
    ["10.1.203.224", "172.16.0.5", "172.31.255.254", "192.168.0.10", "127.0.0.1", "::1"],
)
def test_requests_from_same_network_or_this_pc_pass(address: str) -> None:
    assert get_health_from(address) == 200


@pytest.mark.parametrize(
    "address",
    ["8.8.8.8", "172.32.0.1", "100.64.0.1", "::ffff:8.8.8.8", "2001:4860:4860::8888", "testclient"],
)
def test_requests_from_outside_are_refused(address: str) -> None:
    assert get_health_from(address) == 403


def test_ipv4_inside_ipv6_form_is_judged_by_its_ipv4() -> None:
    assert get_health_from("::ffff:192.168.0.10") == 200


def test_refusal_also_covers_paths_that_do_not_exist() -> None:
    client: TestClient = TestClient(create_app(), client=("8.8.8.8", 50000))

    assert client.get("/").status_code == 403
    assert client.get("/api/unknown").status_code == 403


@pytest.mark.parametrize("address", ["172.15.255.255", "fc00::1", "fe80::1"])
def test_ranges_outside_the_allowed_list_are_refused(address: str) -> None:
    assert get_health_from(address) == 403


def test_forwarded_header_from_outside_is_ignored() -> None:
    client: TestClient = TestClient(create_app(), client=("8.8.8.8", 50000))

    response: Response = client.get("/api/health", headers={"X-Forwarded-For": "192.168.0.10"})

    assert response.status_code == 403


def test_unknown_client_address_is_refused() -> None:
    assert is_allowed_client(None) is False


def test_websocket_from_outside_is_closed() -> None:
    client: TestClient = TestClient(create_app(), client=("8.8.8.8", 50000))

    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect("/ws"):
            pass

    assert closed.value.code == 1008


def test_built_screen_opens_for_same_network_only(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "index.html").write_text("<title>krx-trade-scenario</title>")
    monkeypatch.setenv("KRX_FRONTEND_DIST", str(tmp_path))
    get_settings.cache_clear()
    inside: TestClient = TestClient(create_app(), client=("192.168.0.10", 50000))
    outside: TestClient = TestClient(create_app(), client=("8.8.8.8", 50000))

    assert inside.get("/").status_code == 200
    assert outside.get("/").status_code == 403
