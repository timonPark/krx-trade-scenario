import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.accounts.session_toss import forget_all_session_toss
from tests.conftest import (
    MINA_PASSWORD,
    MINA_SECRET,
    TEST_PASSWORD,
    WRONG_PASSWORD,
    assert_no_secrets,
    lock_account,
    new_client,
)
from tests.fake_toss import (
    FAKE_CLIENT_ID,
    FAKE_PUBLIC_IP,
    PUBLIC_IP_PATH,
    TOSS_READ_PATHS,
    FakeToss,
)

NOT_CHECKED: dict[str, object] = {"address": None, "allowed": None, "checked_at": None}
# IP 확인이 부르는 경로. 토스의 조회와 공인 IP 서비스뿐이다 (주문 API 는 부르지 않는다).
READ_ONLY_PATHS: frozenset[str] = TOSS_READ_PATHS | {PUBLIC_IP_PATH}


def check_ip(client: TestClient, password: str = TEST_PASSWORD) -> Response:
    return client.post("/api/connection/ip-check", json={"password": password})


def ip_status(client: TestClient) -> dict[str, object]:
    return client.get("/api/connection").json()["ip"]


def test_ip_check_requires_login(client: TestClient) -> None:
    assert check_ip(client).status_code == 401


def test_allowed_ip_is_reported_with_address_and_time(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    before: datetime = datetime.now(UTC)

    response: Response = check_ip(toss_connected())

    assert response.status_code == 200
    body: dict[str, object] = response.json()
    assert (body["address"], body["allowed"]) == (FAKE_PUBLIC_IP, True)
    checked_at: datetime = datetime.fromisoformat(str(body["checked_at"]))
    assert before - timedelta(seconds=1) <= checked_at <= datetime.now(UTC)


def test_refused_ip_is_reported_as_not_allowed(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.ip_refused_at = "accounts"

    response: Response = check_ip(client)

    assert response.status_code == 200
    assert (response.json()["address"], response.json()["allowed"]) == (FAKE_PUBLIC_IP, False)


def test_last_result_is_kept_after_a_restart(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    result: dict[str, object] = check_ip(client).json()
    restarted: TestClient = new_client()
    restarted.cookies = client.cookies

    assert ip_status(client) == result
    assert ip_status(restarted) == result


@pytest.mark.parametrize(
    ("locked", "password", "expected"),
    [
        (False, WRONG_PASSWORD, (403, "wrong_password")),
        (True, WRONG_PASSWORD, (423, "locked")),
        (True, TEST_PASSWORD, (423, "locked")),
    ],
)
def test_wrong_password_or_locked_account_does_not_call_toss_and_keeps_the_result(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    locked: bool,
    password: str,
    expected: tuple[int, str],
) -> None:
    client: TestClient = toss_connected()
    last: dict[str, object] = check_ip(client).json()
    fake_toss.paths.clear()
    if locked:
        lock_account(db, "jiho")

    response: Response = check_ip(client, password=password)

    assert (response.status_code, response.json()["reason"]) == expected
    assert fake_toss.paths == []
    assert ip_status(client) == last


def test_wrong_password_counts_toward_the_login_lock(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = toss_connected()

    check_ip(client, password=WRONG_PASSWORD)

    db.expire_all()
    assert db.scalars(select(AccountRow.failed_logins)).one() == 1


def test_account_without_a_toss_key_gets_409(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    response: Response = check_ip(logged_in())

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


@pytest.mark.parametrize(
    ("break_toss", "status", "reason"),
    [(FakeToss.refuse_key, 422, "invalid_key"), (FakeToss.stop_answering, 502, "unreachable")],
)
def test_failed_check_keeps_the_last_result_and_the_toss_connection(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    break_toss: Callable[[FakeToss], None],
    status: int,
    reason: str,
) -> None:
    client: TestClient = toss_connected()
    last: dict[str, object] = check_ip(client).json()
    break_toss(fake_toss)

    response: Response = check_ip(client)

    assert (response.status_code, response.json()) == (status, {"reason": reason})
    assert ip_status(client) == last
    assert client.get("/api/connection").json()["toss"]["connected"] is True


def test_each_account_checks_with_its_own_key_and_keeps_its_own_result(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    jiho: TestClient = toss_connected("jiho")
    mina: TestClient = toss_connected("mina", password=MINA_PASSWORD, secret=MINA_SECRET)
    fake_toss.valid_keys.discard((FAKE_CLIENT_ID, MINA_SECRET))

    assert check_ip(jiho).json()["allowed"] is True
    assert check_ip(mina, MINA_PASSWORD).json() == {"reason": "invalid_key"}
    assert check_ip(mina, TEST_PASSWORD).json() == {"reason": "wrong_password"}
    assert ip_status(mina) == NOT_CHECKED


def test_account_without_a_key_does_not_use_anothers_key(
    logged_in: Callable[..., TestClient],
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
) -> None:
    toss_connected("jiho")
    mina: TestClient = logged_in("mina")
    fake_toss.paths.clear()

    response: Response = check_ip(mina)

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


def test_only_read_only_paths_are_called(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    check_ip(toss_connected())

    assert set(fake_toss.paths) <= READ_ONLY_PATHS
    assert PUBLIC_IP_PATH in fake_toss.paths


def send_every_kind_of_ip_check(client: TestClient, fake: FakeToss) -> list[Response]:
    responses: list[Response] = [check_ip(client), check_ip(client, WRONG_PASSWORD)]
    responses.append(client.post("/api/connection/ip-check", json={"pass": TEST_PASSWORD}))
    responses.append(client.get("/api/connection"))
    fake.valid_keys = set()
    responses.append(check_ip(client))
    return responses


def test_no_response_or_log_reveals_the_key_or_password(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client: TestClient = toss_connected()
    caplog.set_level(logging.DEBUG)

    responses: list[Response] = send_every_kind_of_ip_check(client, fake_toss)

    assert_no_secrets([r.text for r in responses], caplog.text)


def test_request_without_a_password_is_refused_without_calling_toss(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.paths.clear()

    response: Response = client.post("/api/connection/ip-check", json={})

    assert (response.status_code, response.json()) == (422, {"reason": "invalid_request"})
    assert fake_toss.paths == []


def test_unknown_public_address_is_saved_without_an_address(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.public_ip = None

    response: Response = check_ip(client)

    assert (response.json()["address"], response.json()["allowed"]) == (None, True)
    assert ip_status(client) == response.json()


def test_openapi_declares_refusals_for_ip_check(client: TestClient) -> None:
    paths: dict[str, dict[str, dict[str, dict[str, object]]]] = client.get("/openapi.json").json()[
        "paths"
    ]

    responses: dict[str, object] = paths["/api/connection/ip-check"]["post"]["responses"]
    assert {"401", "403", "409", "422", "423", "502"} <= set(responses)


def test_after_restart_the_password_unlocks_the_key_for_the_check(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    """세션의 메모리에 키가 없어도(서버를 다시 켬) 현재 비밀번호로 저장된 키를 풀어 확인한다."""
    client: TestClient = toss_connected()
    forget_all_session_toss()

    assert check_ip(client).status_code == 200
    assert check_ip(client, WRONG_PASSWORD).json() == {"reason": "wrong_password"}
