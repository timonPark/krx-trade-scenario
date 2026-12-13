"""매수 가능 금액: 현재 비밀번호를 다시 받아 그 계정이 고른 계좌의 금액을 토스에서 읽는다 (#66)."""

import logging
from collections.abc import Callable

import pytest
import time_machine
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.session_toss import forget_all_session_toss
from krx_trade_scenario.broker.toss import forget_toss_tokens
from tests.conftest import (
    TEST_PASSWORD,
    WRONG_PASSWORD,
    find_account,
    lock_account,
    save_toss_key,
)
from tests.fake_toss import (
    FAKE_ACCESS_TOKEN,
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FIRST_ACCOUNT_NO,
    SECOND_ACCOUNT_NO,
    TOSS_READ_PATHS,
    FakeToss,
    toss_account,
)

MINA_PASSWORD: str = "미나-비밀번호-5678"
MINA_CLIENT_ID: str = "tsck_live_mina-client-id-for-tests"
MINA_SECRET: str = "mina-client-secret-0123"
# 응답과 로그 어디에도 나오면 안 되는 값: 토스 키, 토큰, 비밀번호, 가리지 않은 계좌번호.
SECRETS: tuple[str, ...] = (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_ACCESS_TOKEN,
    TEST_PASSWORD,
    WRONG_PASSWORD,
    FIRST_ACCOUNT_NO,
    SECOND_ACCOUNT_NO,
)


def read_buying_power(client: TestClient, password: str = TEST_PASSWORD) -> Response:
    return client.post("/api/account/buying-power", json={"password": password})


def test_right_password_reads_the_chosen_account_from_toss(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()

    with time_machine.travel("2026-12-12 14:05 +0900", tick=False):
        response: Response = read_buying_power(client)

    assert response.status_code == 200
    assert response.json() == {"amount": 3000000, "checked_at": "2026-12-12T05:05:00Z"}
    assert fake_toss.buying_power_callers == [(FAKE_CLIENT_ID, "1")]
    assert fake_toss.queries["/api/v1/buying-power"] == "currency=KRW"


def test_wrong_password_is_403_counted_and_toss_is_not_called(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = toss_connected()
    fake_toss.paths.clear()

    response: Response = read_buying_power(client, password=WRONG_PASSWORD)

    assert (response.status_code, response.json()) == (403, {"reason": "wrong_password"})
    assert fake_toss.paths == []
    assert find_account(db, "jiho").failed_logins == 1


def test_locked_account_is_423(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = toss_connected()
    lock_account(db, "jiho")
    fake_toss.paths.clear()

    response: Response = read_buying_power(client)

    assert response.status_code == 423
    assert response.json()["reason"] == "locked"
    assert fake_toss.paths == []


def test_account_without_toss_key_is_409(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    response: Response = read_buying_power(logged_in())

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


def test_not_logged_in_is_401(client: TestClient, fake_toss: FakeToss) -> None:
    assert read_buying_power(client).status_code == 401
    assert fake_toss.paths == []


def test_after_restart_the_password_unlocks_the_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    forget_all_session_toss()
    forget_toss_tokens()

    response: Response = read_buying_power(client)

    assert response.status_code == 200
    assert response.json()["amount"] == 3000000
    assert fake_toss.buying_power_callers == [(FAKE_CLIENT_ID, "1")]


def test_each_account_reads_with_its_own_key_and_account(
    toss_connected: Callable[..., TestClient],
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 2)]
    fake_toss.valid_keys.add((MINA_CLIENT_ID, MINA_SECRET))
    jiho: TestClient = toss_connected()
    mina: TestClient = logged_in("mina", password=MINA_PASSWORD)
    body: dict[str, str] = {
        "client_id": MINA_CLIENT_ID,
        "client_secret": MINA_SECRET,
        "password": MINA_PASSWORD,
        "account_ref": "2",
    }
    assert mina.put("/api/connection/toss", json=body).status_code == 200

    answers: list[Response] = [read_buying_power(mina, password=MINA_PASSWORD)]
    answers.append(read_buying_power(jiho))

    assert [answer.json()["amount"] for answer in answers] == [3000000, 3000000]
    assert fake_toss.buying_power_callers == [(MINA_CLIENT_ID, "2"), (FAKE_CLIENT_ID, "1")]


def test_after_restart_each_account_unlocks_only_its_own_key(
    toss_connected: Callable[..., TestClient],
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
) -> None:
    jiho: TestClient = toss_connected()
    mina: TestClient = logged_in("mina", password=MINA_PASSWORD)
    forget_all_session_toss()

    response: Response = read_buying_power(mina, password=MINA_PASSWORD)

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert read_buying_power(jiho).status_code == 200
    assert fake_toss.buying_power_callers == [(FAKE_CLIENT_ID, "1")]


@pytest.mark.parametrize(
    ("make_fail", "status", "reason"),
    [
        (
            lambda fake: setattr(fake, "buying_power_failure", (403, "ip-not-allowed")),
            422,
            "ip_not_allowed",
        ),
        (lambda fake: fake.stop_answering(), 502, "unreachable"),
        (lambda fake: setattr(fake, "buying_power", "abc"), 502, "unreachable"),
        (lambda fake: setattr(fake, "buying_power_failure", (500, "internal")), 502, "unreachable"),
    ],
)
def test_toss_failure_is_answered_with_its_reason(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    make_fail: Callable[[FakeToss], None],
    status: int,
    reason: str,
) -> None:
    client: TestClient = toss_connected()
    make_fail(fake_toss)

    response: Response = read_buying_power(client)

    assert (response.status_code, response.json()) == (status, {"reason": reason})


def test_refused_key_is_422_invalid_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.refuse_key()
    fake_toss.expire_tokens()

    response: Response = read_buying_power(client)

    assert (response.status_code, response.json()) == (422, {"reason": "invalid_key"})


def test_expired_token_is_renewed_once_and_the_account_header_stays(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    assert read_buying_power(client).status_code == 200
    fake_toss.expire_tokens()

    response: Response = read_buying_power(client)

    assert response.status_code == 200
    # 만료된 토큰의 요청은 거절되어 기록되지 않는다: 처음 하나와 다시 받은 토큰의 하나.
    assert fake_toss.paths.count("/api/v1/buying-power") == 3
    assert fake_toss.buying_power_callers == [(FAKE_CLIENT_ID, "1")] * 2


def test_secrets_stay_out_of_answers_and_logs_and_only_read_paths_are_called(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client: TestClient = toss_connected()
    caplog.set_level(logging.DEBUG)

    answers: list[str] = [read_buying_power(client).text]
    answers.append(read_buying_power(client, password=WRONG_PASSWORD).text)
    forget_all_session_toss()
    answers.append(read_buying_power(client).text)
    fake_toss.buying_power_failure = (500, "internal-error")
    answers.append(read_buying_power(client).text)

    for secret in SECRETS:
        assert all(secret not in answer for answer in answers)
        assert secret not in caplog.text
    assert set(fake_toss.paths) <= TOSS_READ_PATHS


def test_openapi_declares_refusals(client: TestClient) -> None:
    paths: dict[str, dict[str, dict[str, dict[str, object]]]] = client.get("/openapi.json").json()[
        "paths"
    ]

    responses: dict[str, object] = paths["/api/account/buying-power"]["post"]["responses"]

    assert {"401", "403", "409", "422", "423", "502"} <= set(responses)


def test_saving_again_with_another_account_reads_that_account(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 2)]
    client: TestClient = toss_connected()
    assert save_toss_key(client, account_ref="2").status_code == 200

    read_buying_power(client)

    assert fake_toss.buying_power_callers == [(FAKE_CLIENT_ID, "2")]
