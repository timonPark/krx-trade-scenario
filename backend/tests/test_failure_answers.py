from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.outbound import Unreachable


def raise_unreachable() -> None:
    raise Unreachable()


def test_unreachable_raised_by_a_path_becomes_502() -> None:
    app: FastAPI = create_app()
    app.add_api_route("/api/test-unreachable", raise_unreachable)
    # 빌드한 화면을 내주는 "/" 마운트보다 먼저 찾게 맨 앞으로 옮긴다.
    app.router.routes.insert(0, app.router.routes.pop())

    response: Response = TestClient(app, client=("127.0.0.1", 50000)).get("/api/test-unreachable")

    assert (response.status_code, response.json()) == (502, {"reason": "unreachable"})
