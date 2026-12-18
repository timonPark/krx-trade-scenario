from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.accounts.toss_key import WrongPassword
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.outbound import ServiceRefused, Unreachable


class SlowWrongPassword(WrongPassword):
    """하위 클래스도 상위 예외와 같은 응답을 받는지 보려는 예외."""


def raise_unreachable() -> None:
    raise Unreachable()


def raise_telegram_unreachable() -> None:
    raise ServiceRefused("telegram", "unreachable")


def raise_naver_changed() -> None:
    raise ServiceRefused("naver", "naver_changed")


def raise_subclass_of_wrong_password() -> None:
    raise SlowWrongPassword()


def answer_of(path: str, raise_failure: Callable[[], None]) -> Response:
    app: FastAPI = create_app()
    app.add_api_route(path, raise_failure)
    # 빌드한 화면을 내주는 "/" 마운트보다 먼저 찾게 맨 앞으로 옮긴다.
    app.router.routes.insert(0, app.router.routes.pop())
    return TestClient(app, client=("127.0.0.1", 50000)).get(path)


def test_unreachable_raised_by_a_path_becomes_502() -> None:
    response: Response = answer_of("/api/test-unreachable", raise_unreachable)

    assert (response.status_code, response.json()) == (502, {"reason": "unreachable"})


def test_subclass_of_a_failure_gets_the_same_answer() -> None:
    response: Response = answer_of("/api/test-subclass", raise_subclass_of_wrong_password)

    assert (response.status_code, response.json()) == (403, {"reason": "wrong_password"})


def test_service_refusal_that_could_not_reach_becomes_502() -> None:
    response: Response = answer_of("/api/test-telegram", raise_telegram_unreachable)

    assert (response.status_code, response.json()) == (502, {"reason": "unreachable"})


def test_any_service_refusal_becomes_422_with_its_reason() -> None:
    response: Response = answer_of("/api/test-naver", raise_naver_changed)

    assert (response.status_code, response.json()) == (422, {"reason": "naver_changed"})


def test_openapi_lists_the_refusal_reasons() -> None:
    schemas: dict[str, dict[str, object]] = create_app().openapi()["components"]["schemas"]

    assert "wrong_password" in str(schemas["Refusal"]["properties"])
    assert "naver_changed" in str(schemas["MissingItem"]["properties"])
