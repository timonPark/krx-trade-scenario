import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
import time_machine
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.session_toss import (
    find_session_toss,
    forget_all_session_toss,
    has_session_toss,
    hold_session_toss,
)
from krx_trade_scenario.accounts.sessions import session_key
from krx_trade_scenario.accounts.toss_key import UnlockedToss
from krx_trade_scenario.api.auth import SESSION_COOKIE
from tests.conftest import TEST_PASSWORD, find_account, new_client, toss_missing
from tests.fake_toss import (
    FAKE_ACCESS_TOKEN,
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    TOSS_READ_PATHS,
    FakeToss,
)

MINA_PASSWORD: str = "미나-비밀번호-5678"
MINA_CLIENT_ID: str = "tsck_live_mina-client-id-for-tests"
MINA_SECRET: str = "mina-client-secret-0123"


def read_stock(client: TestClient, stock_code: str = "068270") -> Response:
    return client.get(f"/api/stocks/{stock_code}/data")


def log_in(login_id: str = "jiho", password: str = TEST_PASSWORD) -> TestClient:
    """이미 있는 계정으로 새로 로그인한 요청 도구."""
    client: TestClient = new_client()
    body: dict[str, str] = {"login_id": login_id, "password": password}
    assert client.post("/api/auth/login", json=body).status_code == 200
    return client


def session_id_of(client: TestClient) -> str:
    return session_key(str(client.cookies.get(SESSION_COOKIE)))


def test_price_comes_without_password_after_logging_in(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    toss_connected()

    response: Response = read_stock(log_in())

    assert response.status_code == 200
    assert response.json()["stock_code"] == "068270"
    assert response.json()["price"] == {"price": 100000, "at": "2026-12-11T10:15:00+09:00"}
    assert toss_missing(response.json()) == []


def test_saving_the_key_lets_the_same_session_read_prices(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    assert read_stock(toss_connected()).status_code == 200


def test_logging_out_forgets_the_session_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    toss_connected()
    client: TestClient = log_in()
    session_id: str = session_id_of(client)
    assert has_session_toss(session_id)

    client.post("/api/auth/logout")

    assert read_stock(client).status_code == 401
    assert not has_session_toss(session_id)


def test_expired_session_is_refused_and_its_key_forgotten(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    toss_connected()
    with time_machine.travel("2026-12-11 09:00 +0900", tick=False) as traveller:
        client: TestClient = log_in()
        session_id: str = session_id_of(client)
        traveller.shift(60 * 60 * 12 + 1)

        response: Response = read_stock(client)

    assert response.status_code == 401
    assert not has_session_toss(session_id)


def test_after_restart_the_session_must_log_in_again(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    forget_all_session_toss()
    fake_toss.paths.clear()

    response: Response = read_stock(client)

    assert (response.status_code, response.json()) == (409, {"reason": "toss_key_locked"})
    assert fake_toss.paths == []


def test_account_without_toss_key_is_told_to_add_one(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    response: Response = read_stock(logged_in())

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


def test_each_account_reads_with_its_own_key(
    toss_connected: Callable[..., TestClient],
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
) -> None:
    fake_toss.valid_keys.add((MINA_CLIENT_ID, MINA_SECRET))
    jiho: TestClient = toss_connected()
    mina: TestClient = logged_in("mina", password=MINA_PASSWORD)
    body: dict[str, str] = {
        "client_id": MINA_CLIENT_ID,
        "client_secret": MINA_SECRET,
        "password": MINA_PASSWORD,
        "account_ref": "1",
    }
    assert mina.put("/api/connection/toss", json=body).status_code == 200

    read_stock(mina)
    read_stock(jiho)

    assert fake_toss.price_callers == [MINA_CLIENT_ID, FAKE_CLIENT_ID]


def test_token_is_reused_and_renewed_once_when_expired(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.paths.clear()

    read_stock(client)
    read_stock(client)
    assert fake_toss.token_count() == 1

    fake_toss.expire_tokens()
    response: Response = read_stock(client)

    assert response.json()["price"] is not None
    assert fake_toss.token_count() == 2


def test_token_revoked_by_another_call_is_renewed(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    read_stock(client)
    assert client.post("/api/connection/ip-check", json={"password": TEST_PASSWORD}).is_success

    response: Response = read_stock(client)

    assert response.json()["price"] is not None


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        ((500, "internal-error"), "unreachable"),
        ((404, "stock-not-found"), "stock_not_found"),
        ((403, "ip-not-allowed"), "ip_not_allowed"),
    ],
)
def test_failed_price_is_listed_as_missing_not_zero(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    failure: tuple[int, str],
    reason: str,
) -> None:
    client: TestClient = toss_connected()
    fake_toss.price_failure = failure

    response: Response = read_stock(client)

    assert response.status_code == 200
    assert response.json()["price"] is None
    assert toss_missing(response.json()) == [{"item": "price", "reason": reason}]


def test_unreachable_toss_is_listed_as_missing(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.stop_answering()

    response: Response = read_stock(client)

    assert {"item": "price", "reason": "unreachable"} in toss_missing(response.json())


@pytest.mark.parametrize("stock_code", ["06827", "abcdef", "0682700"])
def test_wrong_stock_code_is_refused_without_calling_toss(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, stock_code: str
) -> None:
    client: TestClient = toss_connected()
    fake_toss.paths.clear()

    response: Response = read_stock(client, stock_code)

    assert response.status_code == 422
    assert fake_toss.paths == []


def test_secrets_stay_out_of_answers_and_logs_and_only_read_paths_are_called(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client: TestClient = toss_connected()
    caplog.set_level(logging.DEBUG)

    answers: list[str] = [read_stock(client).text]
    fake_toss.price_failure = (500, "internal-error")
    answers.append(read_stock(client).text)

    for secret in (FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FAKE_ACCESS_TOKEN):
        assert all(secret not in answer for answer in answers)
        assert secret not in caplog.text
    assert set(fake_toss.paths) <= TOSS_READ_PATHS


def test_replacing_the_key_changes_it_for_every_session_of_the_account(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.valid_keys.add((MINA_CLIENT_ID, MINA_SECRET))
    first: TestClient = toss_connected()
    second: TestClient = log_in()
    body: dict[str, str] = {
        "client_id": MINA_CLIENT_ID,
        "client_secret": MINA_SECRET,
        "password": TEST_PASSWORD,
        "account_ref": "1",
    }
    assert first.put("/api/connection/toss", json=body).status_code == 200

    read_stock(second)

    assert fake_toss.price_callers == [MINA_CLIENT_ID]


def test_expired_session_cookie_that_still_arrives_is_refused_and_forgotten(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    toss_connected()
    with time_machine.travel("2026-12-11 09:00 +0900", tick=False) as traveller:
        client: TestClient = log_in()
        token: str = str(client.cookies.get(SESSION_COOKIE))
        traveller.shift(60 * 60 * 12 + 1)
        client.cookies.set(SESSION_COOKIE, token)

        response: Response = read_stock(client)

    assert response.status_code == 401
    assert not has_session_toss(session_key(token))


def test_key_is_forgotten_at_session_end_without_any_request(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    session_id: str = session_id_of(client)
    unlocked: UnlockedToss | None = find_session_toss(session_id, 1)
    assert unlocked is not None

    hold_session_toss(session_id, 1, unlocked, datetime.now(UTC) + timedelta(seconds=0.1))
    time.sleep(0.3)

    assert not has_session_toss(session_id)


def test_suspended_account_session_loses_its_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = toss_connected()
    session_id: str = session_id_of(client)
    find_account(db, "jiho").suspended = True
    db.commit()

    assert read_stock(client).status_code == 403
    assert not has_session_toss(session_id)


def test_logging_out_one_session_keeps_the_other(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    first: TestClient = toss_connected()
    second: TestClient = log_in()

    first.post("/api/auth/logout")

    assert read_stock(second).json()["price"] is not None


def test_replacing_one_accounts_key_leaves_other_accounts_alone(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.valid_keys.add((MINA_CLIENT_ID, MINA_SECRET))
    jiho: TestClient = toss_connected()
    mina: TestClient = toss_connected("mina", password=MINA_PASSWORD)
    body: dict[str, str] = {
        "client_id": MINA_CLIENT_ID,
        "client_secret": MINA_SECRET,
        "password": MINA_PASSWORD,
        "account_ref": "1",
    }
    assert mina.put("/api/connection/toss", json=body).status_code == 200

    read_stock(jiho)

    assert fake_toss.price_callers == [FAKE_CLIENT_ID]


def test_refused_key_is_listed_as_invalid_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.refuse_key()

    response: Response = read_stock(client)

    assert {"item": "price", "reason": "invalid_key"} in toss_missing(response.json())


def test_token_is_renewed_only_once_per_request(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    read_stock(client)
    fake_toss.price_failure = (401, "expired-token")
    tokens_before: int = fake_toss.token_count()

    response: Response = read_stock(client)

    assert toss_missing(response.json()) == [{"item": "price", "reason": "unreachable"}]
    assert fake_toss.token_count() == tokens_before + 1


@pytest.mark.parametrize(
    "result",
    [[], [{"symbol": "068270", "timestamp": "2026-12-11T10:15:00+09:00", "lastPrice": "-"}]],
)
def test_unreadable_price_is_listed_as_missing(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    result: list[dict[str, object]],
) -> None:
    client: TestClient = toss_connected()
    fake_toss.price_result = result

    response: Response = read_stock(client)

    assert toss_missing(response.json()) == [{"item": "price", "reason": "unreachable"}]
