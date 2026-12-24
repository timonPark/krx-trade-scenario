"""판정을 뒤에서 돌리기: 바로 답하기, 차례, 다시 읽기, 서버를 다시 켰을 때 (가짜 토스 서버)."""

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.config import Settings
from krx_trade_scenario.history.events import add_event, list_request_events
from krx_trade_scenario.history.models import EventRow
from krx_trade_scenario.writability import background, judging
from krx_trade_scenario.writability.background import get_judging_queue
from krx_trade_scenario.writability.models import StrategyRequestRow
from krx_trade_scenario.writability.steps import JudgmentStep
from tests.conftest import (
    MINA_CLIENT_ID,
    MINA_PASSWORD,
    MINA_SECRET,
    UseSettings,
    assert_no_secrets,
    find_account,
    log_in_again,
)
from tests.fake_toss import FAKE_CLIENT_SECRET, FakeToss
from tests.strategy_asking import ask, is_finished, judged, read, read_when

Connect = Callable[..., TestClient]
pytestmark = pytest.mark.usefixtures("fake_naver")
LATEST: str = "/api/strategy-requests/latest"


def is_at(stage: str) -> Callable[[dict[str, Any]], bool]:
    return lambda body: body["stage"] == stage


def candle_calls(fake_toss: FakeToss) -> int:
    return fake_toss.paths.count("/api/v1/candles")


def wait_for_candle_call(fake_toss: FakeToss) -> None:
    """단계는 일봉을 부르기 전에 저장되므로, 첫 호출이 닿을 때까지 기다린다."""
    deadline: float = time.monotonic() + 5.0
    while candle_calls(fake_toss) == 0:
        assert time.monotonic() < deadline
        time.sleep(0.01)


def test_answer_does_not_wait_for_the_judgment(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_gate.clear()

    response: Response = ask(client)

    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    assert (body["status"], body["stage"], body["lines"]) == ("judging", "waiting_turn", [])
    assert read_when(client, body["id"], is_at("stock_code"))["status"] == "judging"
    fake_toss.candle_gate.set()
    assert read_when(client, body["id"], is_finished)["stage"] == "waiting_next"


def test_second_request_waits_for_its_turn(toss_connected: Connect, fake_toss: FakeToss) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_gate.clear()

    first, second = ask(client).json()["id"], ask(client).json()["id"]

    wait_for_candle_call(fake_toss)
    assert (read(client, second)["stage"], candle_calls(fake_toss)) == ("waiting_turn", 1)
    fake_toss.candle_gate.set()
    assert read_when(client, first, is_finished)["stage"] == "waiting_next"
    assert read_when(client, second, is_finished)["stage"] == "waiting_next"


def test_limit_of_two_judges_two_at_once(
    toss_connected: Connect, fake_toss: FakeToss, use_settings: UseSettings
) -> None:
    use_settings(KRX_JUDGING_LIMIT="2")
    client: TestClient = toss_connected()
    fake_toss.candle_gate.clear()

    asked: list[int] = [ask(client).json()["id"] for _ in range(3)]

    for request_id in asked[:2]:
        read_when(client, request_id, is_at("stock_code"))
    assert read(client, asked[2])["stage"] == "waiting_turn"
    fake_toss.candle_gate.set()
    read_when(client, asked[2], is_finished)


def test_logout_stops_the_running_judgment_and_the_waiting_one(
    toss_connected: Connect, fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_gate.clear()
    first, second = ask(client).json()["id"], ask(client).json()["id"]
    wait_for_candle_call(fake_toss)

    client.post("/api/auth/logout")
    fake_toss.candle_gate.set()

    again: TestClient = log_in_again()
    stopped: dict[str, Any] = read_when(again, first, is_finished)
    assert stopped["reason"] == "writing_failed"
    assert [line["result"] for line in stopped["lines"]] == ["passed", "not_checked"]
    assert read_when(again, second, is_finished)["reason"] == "writing_failed"
    assert candle_calls(fake_toss) == 1


def test_unexpected_error_ends_the_request_and_the_next_one_is_judged(
    toss_connected: Connect, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def break_down(*args: object) -> None:
        raise RuntimeError(f"키 {FAKE_CLIENT_SECRET}")

    client: TestClient = toss_connected()
    caplog.set_level(logging.DEBUG)
    with monkeypatch.context() as patch:
        patch.setattr(judging, "themes_of", break_down)
        broken: dict[str, Any] = judged(client)

    assert (broken["status"], broken["reason"]) == ("rejected", "writing_failed")
    assert [line["result"] for line in broken["lines"]] == ["not_checked", "not_checked"]
    assert "RuntimeError" in caplog.text
    assert_no_secrets([], caplog.text)
    assert judged(client)["stage"] == "waiting_next"


def test_error_in_a_later_step_keeps_the_lines_already_judged(
    toss_connected: Connect, monkeypatch: pytest.MonkeyPatch
) -> None:
    def break_down(*args: object) -> None:
        raise RuntimeError

    broken_step: JudgmentStep = JudgmentStep("daily_count", break_down)
    monkeypatch.setattr(judging, "STEPS", (judging.STEPS[0], broken_step))

    body: dict[str, Any] = judged(toss_connected())

    assert body["reason"] == "writing_failed"
    assert [line["result"] for line in body["lines"]] == ["passed", "not_checked"]


def test_failure_is_saved_again_when_the_store_comes_back(
    toss_connected: Connect, monkeypatch: pytest.MonkeyPatch
) -> None:
    client: TestClient = toss_connected()
    save = background.fail_request
    tries: list[int] = []

    def fail_once(db: Session, request: StrategyRequestRow) -> None:
        tries.append(request.id)
        if len(tries) == 1:
            raise OperationalError("UPDATE", {}, Exception("연결 끊김"))
        save(db, request)

    def break_down(*args: object) -> None:
        raise RuntimeError

    monkeypatch.setattr(background, "SAVE_AGAIN_SECONDS", 0.01, raising=False)
    monkeypatch.setattr(background, "fail_request", fail_once)
    monkeypatch.setattr(judging, "themes_of", break_down)

    assert judged(client)["reason"] == "writing_failed"
    assert len(tries) == 2


def test_request_already_ended_is_not_judged_again(
    db: Session, toss_connected: Connect, fake_toss: FakeToss
) -> None:
    """서버를 하나 더 켜면 줄에 있던 요청이 먼저 작성 실패로 끝날 수 있다."""
    client: TestClient = toss_connected()
    fake_toss.candle_gate.clear()
    first, second = ask(client).json()["id"], ask(client).json()["id"]
    wait_for_candle_call(fake_toss)
    row: StrategyRequestRow | None = db.get(StrategyRequestRow, second)
    assert row is not None
    judging.fail_request(db, row)
    ended: dict[str, Any] = read(client, second)

    fake_toss.candle_gate.set()
    read_when(client, first, is_finished)
    get_judging_queue().wait_until_empty()

    assert read(client, second) == ended


def test_name_is_fetched_after_the_first_step_is_shown(
    toss_connected: Connect, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str | None] = []
    describe = judging.describe_stock

    def record_stage(db: Session, request: StrategyRequestRow, *rest: Any) -> None:
        seen.append(request.stage)
        describe(db, request, *rest)

    monkeypatch.setattr(judging, "describe_stock", record_stage)
    judged(toss_connected())

    assert seen == ["stock_code"]


def test_queue_is_made_once_before_requests_come(db: Session) -> None:
    """첫 요청 둘이 겹쳐도 줄이 둘 생기지 않게, 서버를 켤 때 만든다."""
    get_judging_queue.cache_clear()
    restart_server()

    assert get_judging_queue.cache_info().currsize == 1


def test_judging_limit_must_be_at_least_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KRX_JUDGING_LIMIT", "0")

    with pytest.raises(ValidationError):
        Settings()


def test_latest_request_is_read_without_its_number(toss_connected: Connect) -> None:
    client: TestClient = toss_connected()
    assert (client.get(LATEST).status_code, client.get(LATEST).json()) == (200, None)
    judged(client)

    newest: dict[str, Any] = judged(client, "005930")

    assert client.get(LATEST).json() == newest


def test_latest_request_of_another_account_is_not_shown(toss_connected: Connect) -> None:
    judged(toss_connected())
    mina: TestClient = toss_connected("mina", MINA_PASSWORD, MINA_CLIENT_ID, MINA_SECRET)

    assert (mina.get(LATEST).status_code, mina.get(LATEST).json()) == (200, None)


def test_latest_request_needs_a_login(client: TestClient) -> None:
    assert client.get(LATEST).status_code == 401


def leave_request(db: Session, stage: str | None) -> int:
    """서버가 꺼질 때 판정중으로 남은 요청."""
    account: AccountRow = find_account(db, "jiho")
    row: StrategyRequestRow = StrategyRequestRow(
        account_id=account.id,
        stock_code="068270",
        status="judging",
        stage=stage,
        requested_at=datetime.now(UTC),
    )
    db.add(row)
    db.commit()
    return row.id


def restart_server() -> None:
    """서버를 켜고 끈다. TestClient 는 with 로 열 때만 켤 때의 일을 한다."""
    with TestClient(create_app()):
        pass


@pytest.mark.parametrize("stage", ["stock_code", "daily_count", "waiting_turn", None])
def test_request_cut_off_by_a_restart_becomes_writing_failed(
    db: Session, logged_in: Connect, stage: str | None
) -> None:
    client: TestClient = logged_in()
    request_id: int = leave_request(db, stage)

    restart_server()

    body: dict[str, Any] = read(client, request_id)
    assert (body["status"], body["stage"], body["reason"]) == ("rejected", None, "writing_failed")
    assert body["decided_at"] is not None
    events: list[EventRow] = list_request_events(db, find_account(db, "jiho").id, request_id)
    assert [(e.kind, e.actor, e.content["reason"]) for e in events] == [
        ("request_rejected", "checker", "writing_failed")
    ]


def test_steps_judged_before_the_restart_stay_in_the_table(db: Session, logged_in: Connect) -> None:
    client: TestClient = logged_in()
    request_id: int = leave_request(db, "daily_count")
    line: dict[str, object] = {"item": "stock_code", "result": "passed", "value": "있음"}
    add_event(db, find_account(db, "jiho").id, request_id, "step_judged", "checker", line)
    db.commit()

    restart_server()

    lines: list[dict[str, Any]] = read(client, request_id)["lines"]
    assert [(line["item"], line["result"]) for line in lines] == [
        ("stock_code", "passed"),
        ("daily_count", "not_checked"),
    ]


def test_request_waiting_for_the_next_step_survives_a_restart(
    db: Session, logged_in: Connect
) -> None:
    client: TestClient = logged_in()
    request_id: int = leave_request(db, "waiting_next")
    before: dict[str, Any] = read(client, request_id)

    restart_server()

    assert read(client, request_id) == before
    assert before["stage"] == "waiting_next"


def test_finished_request_survives_a_restart(toss_connected: Connect, fake_toss: FakeToss) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_count = 10
    before: dict[str, Any] = judged(client)

    restart_server()

    assert read(client, before["id"]) == before
