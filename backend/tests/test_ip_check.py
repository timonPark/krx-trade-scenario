import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from tests.conftest import TEST_PASSWORD, new_client
from tests.fake_toss import (
    FAKE_ACCESS_TOKEN,
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_PUBLIC_IP,
    FIRST_ACCOUNT_NO,
    FakeToss,
)

WRONG_PASSWORD: str = "틀린-비밀번호-0000"
MINA_PASSWORD: str = "미나-비밀번호-5678"
MINA_SECRET: str = "mina-client-secret-0123"
NOT_CHECKED: dict[str, object] = {"address": None, "allowed": None, "checked_at": None}
# 이 이슈가 부르는 경로. 주문 API 는 부르지 않는다.
READ_ONLY_PATHS: set[str] = {"/oauth2/token", "/api/v1/accounts", "/ip"}


def save_toss_key(
    client: TestClient, secret: str = FAKE_CLIENT_SECRET, password: str = TEST_PASSWORD
) -> None:
    body: dict[str, str] = {
        "client_id": FAKE_CLIENT_ID,
        "client_secret": secret,
        "password": password,
        "account_ref": "1",
    }
    assert client.put("/api/connection/toss", json=body).status_code == 200


def check_ip(client: TestClient, password: str = TEST_PASSWORD) -> Response:
    return client.post("/api/connection/ip-check", json={"password": password})


def ip_status(client: TestClient) -> dict[str, object]:
    return client.get("/api/connection").json()["ip"]


def connected_client(logged_in: Callable[..., TestClient], login_id: str = "jiho") -> TestClient:
    client: TestClient = logged_in(login_id)
    save_toss_key(client)
    return client


def test_ip_check_requires_login(client: TestClient) -> None:
    assert check_ip(client).status_code == 401


def test_allowed_ip_is_reported_with_address_and_time(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    before: datetime = datetime.now(UTC)

    response: Response = check_ip(connected_client(logged_in))

    assert response.status_code == 200
    body: dict[str, object] = response.json()
    assert (body["address"], body["allowed"]) == (FAKE_PUBLIC_IP, True)
    checked_at: datetime = datetime.fromisoformat(str(body["checked_at"]))
    assert before - timedelta(seconds=1) <= checked_at <= datetime.now(UTC)


def test_refused_ip_is_reported_as_not_allowed(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = connected_client(logged_in)
    fake_toss.ip_refused_at = "accounts"

    response: Response = check_ip(client)

    assert response.status_code == 200
    assert (response.json()["address"], response.json()["allowed"]) == (FAKE_PUBLIC_IP, False)


def test_last_result_is_kept_after_a_restart(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = connected_client(logged_in)
    result: dict[str, object] = check_ip(client).json()
    restarted: TestClient = new_client()
    restarted.cookies = client.cookies

    assert ip_status(client) == result
    assert ip_status(restarted) == result


def lock(db: Session) -> None:
    account: AccountRow = db.scalars(select(AccountRow)).one()
    account.locked_until = datetime.now(UTC) + timedelta(minutes=10)
    db.commit()


@pytest.mark.parametrize(
    ("locked", "password", "expected"),
    [
        (False, WRONG_PASSWORD, (403, "wrong_password")),
        (True, WRONG_PASSWORD, (423, "locked")),
        (True, TEST_PASSWORD, (423, "locked")),
    ],
)
def test_wrong_password_or_locked_account_does_not_call_toss_and_keeps_the_result(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    locked: bool,
    password: str,
    expected: tuple[int, str],
) -> None:
    client: TestClient = connected_client(logged_in)
    last: dict[str, object] = check_ip(client).json()
    fake_toss.paths.clear()
    if locked:
        lock(db)

    response: Response = check_ip(client, password=password)

    assert (response.status_code, response.json()["reason"]) == expected
    assert fake_toss.paths == []
    assert ip_status(client) == last


def test_wrong_password_counts_toward_the_login_lock(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = connected_client(logged_in)

    check_ip(client, password=WRONG_PASSWORD)

    db.expire_all()
    assert db.scalars(select(AccountRow.failed_logins)).one() == 1


def test_account_without_a_toss_key_gets_409(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    response: Response = check_ip(logged_in())

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


def refuse_key(fake: FakeToss) -> None:
    fake.valid_keys = set()


def stop_answering(fake: FakeToss) -> None:
    fake.forced_status = 503


@pytest.mark.parametrize(
    ("break_toss", "status", "reason"),
    [(refuse_key, 422, "invalid_key"), (stop_answering, 502, "unreachable")],
)
def test_failed_check_keeps_the_last_result_and_the_toss_connection(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    break_toss: Callable[[FakeToss], None],
    status: int,
    reason: str,
) -> None:
    client: TestClient = connected_client(logged_in)
    last: dict[str, object] = check_ip(client).json()
    break_toss(fake_toss)

    response: Response = check_ip(client)

    assert (response.status_code, response.json()) == (status, {"reason": reason})
    assert ip_status(client) == last
    assert client.get("/api/connection").json()["toss"]["connected"] is True


def test_each_account_checks_with_its_own_key_and_keeps_its_own_result(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.valid_keys.add((FAKE_CLIENT_ID, MINA_SECRET))
    jiho: TestClient = connected_client(logged_in, "jiho")
    mina: TestClient = logged_in("mina", password=MINA_PASSWORD)
    save_toss_key(mina, secret=MINA_SECRET, password=MINA_PASSWORD)
    fake_toss.valid_keys.discard((FAKE_CLIENT_ID, MINA_SECRET))

    assert check_ip(jiho).json()["allowed"] is True
    assert check_ip(mina, MINA_PASSWORD).json() == {"reason": "invalid_key"}
    assert check_ip(mina, TEST_PASSWORD).json() == {"reason": "wrong_password"}
    assert ip_status(mina) == NOT_CHECKED


def test_account_without_a_key_does_not_use_anothers_key(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    connected_client(logged_in, "jiho")
    mina: TestClient = logged_in("mina")
    fake_toss.paths.clear()

    response: Response = check_ip(mina)

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})
    assert fake_toss.paths == []


def test_only_read_only_paths_are_called(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    check_ip(connected_client(logged_in))

    assert set(fake_toss.paths) <= READ_ONLY_PATHS
    assert "/ip" in fake_toss.paths


def send_every_kind_of_ip_check(client: TestClient, fake: FakeToss) -> list[Response]:
    responses: list[Response] = [check_ip(client), check_ip(client, WRONG_PASSWORD)]
    responses.append(client.post("/api/connection/ip-check", json={"pass": TEST_PASSWORD}))
    responses.append(client.get("/api/connection"))
    fake.valid_keys = set()
    responses.append(check_ip(client))
    return responses


def test_no_response_or_log_reveals_the_key_or_password(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client: TestClient = connected_client(logged_in)
    caplog.set_level(logging.DEBUG)

    responses: list[Response] = send_every_kind_of_ip_check(client, fake_toss)

    secrets: list[str] = [FAKE_CLIENT_SECRET, FAKE_CLIENT_ID, FAKE_ACCESS_TOKEN, FIRST_ACCOUNT_NO]
    for text in [r.text for r in responses] + [caplog.text]:
        for secret in secrets + [TEST_PASSWORD, WRONG_PASSWORD]:
            assert secret not in text


def test_request_without_a_password_is_refused_without_calling_toss(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = connected_client(logged_in)
    fake_toss.paths.clear()

    response: Response = client.post("/api/connection/ip-check", json={})

    assert (response.status_code, response.json()) == (422, {"reason": "invalid_request"})
    assert fake_toss.paths == []


def test_unknown_public_address_is_saved_without_an_address(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = connected_client(logged_in)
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
