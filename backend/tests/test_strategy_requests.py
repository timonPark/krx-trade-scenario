"""전략 요청과 작성 가능 판정의 첫 두 단계 (가짜 토스 서버)."""

import json
import logging
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.session_toss import forget_all_session_toss
from krx_trade_scenario.history.models import EventRow
from krx_trade_scenario.writability.models import StrategyRequestRow
from tests.conftest import MINA_CLIENT_ID, MINA_PASSWORD, MINA_SECRET, assert_no_secrets
from tests.fake_naver import FakeNaver
from tests.fake_toss import TOSS_READ_PATHS, FakeToss

Connect = Callable[..., TestClient]
pytestmark = pytest.mark.usefixtures("fake_naver")
NOT_CHECKED_DAILY: dict[str, object] = {
    "item": "daily_count",
    "result": "not_checked",
    "value": None,
    "missing_reason": None,
}


def ask(client: TestClient, stock_code: str = "068270") -> Response:
    return client.post("/api/strategy-requests", json={"stock_code": stock_code})


def saved_events(db: Session) -> list[EventRow]:
    return list(db.scalars(select(EventRow).order_by(EventRow.id)))


def test_passing_request_gets_an_id_and_waits_for_the_next_step(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    fake_toss.candle_count = 120

    response: Response = ask(toss_connected())

    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    assert isinstance(body["id"], int)
    assert (body["status"], body["stage"]) == ("judging", "waiting_next")
    assert (body["reason"], body["decided_at"]) == (None, None)
    assert [(line["item"], line["result"]) for line in body["lines"]] == [
        ("stock_code", "passed"),
        ("daily_count", "passed"),
    ]
    assert body["lines"][1]["value"] == "최근 120거래일 확인 (120거래일 이상)"


@pytest.mark.parametrize("count", [0, 119])
def test_too_few_daily_candles_is_rejected_with_its_value(
    toss_connected: Connect, fake_toss: FakeToss, count: int
) -> None:
    fake_toss.candle_count = count

    body: dict[str, Any] = ask(toss_connected()).json()

    assert (body["status"], body["stage"], body["reason"]) == ("rejected", None, "few_trading_days")
    assert body["decided_at"] is not None
    assert body["lines"][1]["result"] == "failed"
    assert body["lines"][1]["value"] == f"{count}거래일 (120거래일 이상이어야 함)"


def test_unknown_stock_is_rejected_and_the_next_step_is_not_checked(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    fake_toss.histories = {}

    body: dict[str, Any] = ask(toss_connected(), "999999").json()

    assert (body["status"], body["reason"]) == ("rejected", "stock_not_found")
    assert body["lines"][0]["result"] == "failed"
    assert body["lines"][1] == NOT_CHECKED_DAILY


def test_unreachable_toss_is_rejected_as_missing_data(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    fake_toss.candle_failure = (500, "internal-error")

    body: dict[str, Any] = ask(toss_connected()).json()

    assert (body["status"], body["reason"]) == ("rejected", "no_data")
    assert body["lines"][0]["result"] == "missing"
    assert body["lines"][0]["missing_reason"] == "unreachable"
    assert body["lines"][1] == NOT_CHECKED_DAILY


def test_request_and_judgment_are_left_in_the_history(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    fake_toss.candle_count = 10

    request_id: int = ask(toss_connected()).json()["id"]

    events: list[EventRow] = saved_events(db)
    assert [(e.kind, e.actor) for e in events] == [
        ("strategy_requested", "user"),
        ("step_judged", "checker"),
        ("step_judged", "checker"),
        ("request_rejected", "checker"),
    ]
    assert {e.request_id for e in events} == {request_id}
    assert {e.strategy_id for e in events} == {None}
    assert events[0].content == {"stock_code": "068270"}
    assert events[3].content == {"reason": "few_trading_days", "not_checked": []}


def test_saved_request_reads_the_same_as_the_answer(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.histories = {}
    asked: dict[str, Any] = ask(client).json()

    assert client.get(f"/api/strategy-requests/{asked['id']}").json() == asked


def test_another_account_cannot_read_the_request(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    request_id: int = ask(toss_connected()).json()["id"]
    mina: TestClient = toss_connected("mina", MINA_PASSWORD, MINA_CLIENT_ID, MINA_SECRET)

    response: Response = mina.get(f"/api/strategy-requests/{request_id}")

    assert (response.status_code, response.json()) == (404, {"reason": "request_not_found"})


def test_asking_the_same_stock_twice_leaves_two_requests(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()

    assert ask(client).json()["id"] != ask(client).json()["id"]
    assert len(list(db.scalars(select(StrategyRequestRow)))) == 2


def test_account_without_a_toss_key_is_told_before_asking(
    db: Session, logged_in: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = logged_in()

    for response in (client.get("/api/strategy-requests/ready"), ask(client)):
        assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert saved_events(db) == []


def test_account_whose_key_is_locked_is_told_to_log_in_again(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    forget_all_session_toss()

    for response in (client.get("/api/strategy-requests/ready"), ask(client)):
        assert (response.status_code, response.json()) == (409, {"reason": "toss_key_locked"})
    assert saved_events(db) == []


def test_account_with_its_key_is_ready(toss_connected: Connect, fake_toss: FakeToss) -> None:
    response: Response = toss_connected().get("/api/strategy-requests/ready")

    assert (response.status_code, response.json()) == (200, {"ready": True})


def test_requests_need_a_login(client: TestClient) -> None:
    assert client.get("/api/strategy-requests/ready").status_code == 401
    assert client.get("/api/strategy-requests/1").status_code == 401
    assert ask(client).status_code == 401


def test_wrong_stock_code_is_refused_without_a_request(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    response: Response = ask(toss_connected(), "06827")

    assert (response.status_code, response.json()) == (422, {"reason": "invalid_request"})
    assert saved_events(db) == []


def test_small_letters_are_saved_as_capitals_and_only_read_paths_are_called(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    assert ask(toss_connected(), "00680k").json()["stock_code"] == "00680K"
    assert set(fake_toss.paths) <= TOSS_READ_PATHS


def test_passing_request_is_recorded_and_reads_the_same(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()

    asked: dict[str, Any] = ask(client).json()

    kinds: list[str] = [event.kind for event in saved_events(db)]
    assert kinds == ["strategy_requested", "step_judged", "step_judged"]
    assert client.get(f"/api/strategy-requests/{asked['id']}").json() == asked


def test_secrets_stay_out_of_answers_history_and_logs(
    db: Session, toss_connected: Connect, fake_toss: FakeToss, caplog: pytest.LogCaptureFixture
) -> None:
    client: TestClient = toss_connected()
    caplog.set_level(logging.DEBUG)

    shown: list[str] = [ask(client).text]
    fake_toss.candle_failure = (500, "internal-error")
    shown.append(ask(client).text)
    shown.extend(json.dumps(event.content, ensure_ascii=False) for event in saved_events(db))

    assert_no_secrets(shown, caplog.text)


def test_request_number_too_big_for_the_store_is_refused(toss_connected: Connect) -> None:
    response: Response = toss_connected().get(f"/api/strategy-requests/{2**63}")

    assert (response.status_code, response.json()) == (422, {"reason": "invalid_request"})


def test_request_carries_the_stock_name(toss_connected: Connect, fake_toss: FakeToss) -> None:
    client: TestClient = toss_connected()

    asked: dict[str, Any] = ask(client).json()

    assert asked["stock_name"] == "셀트리온"
    assert client.get(f"/api/strategy-requests/{asked['id']}").json()["stock_name"] == "셀트리온"


def test_missing_stock_name_does_not_stop_the_judgment(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    fake_toss.stocks_failure = (500, "internal-error")

    body: dict[str, Any] = ask(toss_connected()).json()

    assert (body["stock_name"], body["stage"]) == (None, "waiting_next")


def test_unknown_stock_has_no_name(toss_connected: Connect, fake_toss: FakeToss) -> None:
    fake_toss.histories = {}

    body: dict[str, Any] = ask(toss_connected(), "999999").json()

    assert (body["stock_name"], body["reason"]) == (None, "stock_not_found")


def test_request_carries_the_themes(toss_connected: Connect, fake_naver: FakeNaver) -> None:
    fake_naver.themes = {"바이오시밀러": ["068270"], "반도체": ["005930"]}
    client: TestClient = toss_connected()

    asked: dict[str, Any] = ask(client).json()

    assert asked["stock_themes"] == ["바이오시밀러"]
    assert client.get(f"/api/strategy-requests/{asked['id']}").json() == asked


def test_missing_themes_do_not_stop_the_judgment(
    toss_connected: Connect, fake_naver: FakeNaver
) -> None:
    fake_naver.status = 500

    body: dict[str, Any] = ask(toss_connected()).json()

    assert (body["stock_themes"], body["stage"]) == (None, "waiting_next")


def test_stock_in_no_theme_differs_from_missing_themes(
    toss_connected: Connect, fake_naver: FakeNaver
) -> None:
    fake_naver.themes = {"반도체": ["005930"]}

    assert ask(toss_connected()).json()["stock_themes"] == []
