from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from tests.conftest import TEST_PASSWORD, new_client
from tests.fake_toss import FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FAKE_PUBLIC_IP, FakeToss

WRONG_PASSWORD: str = "틀린-비밀번호-0000"
NOT_CHECKED: dict[str, object] = {"address": None, "allowed": None, "checked_at": None}
# 이 이슈가 부르는 경로. 주문 API 는 부르지 않는다.
READ_ONLY_PATHS: set[str] = {"/oauth2/token", "/api/v1/accounts", "/ip"}


def save_toss_key(client: TestClient) -> None:
    body: dict[str, str] = {
        "client_id": FAKE_CLIENT_ID,
        "client_secret": FAKE_CLIENT_SECRET,
        "password": TEST_PASSWORD,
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


@pytest.mark.parametrize("locked", [False, True])
def test_wrong_password_or_locked_account_does_not_call_toss(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session, locked: bool
) -> None:
    client: TestClient = connected_client(logged_in)
    fake_toss.paths.clear()
    if locked:
        account: AccountRow = db.scalars(select(AccountRow)).one()
        account.locked_until = datetime.now(UTC) + timedelta(minutes=10)
        db.commit()

    response: Response = check_ip(client, password=WRONG_PASSWORD)

    expected: tuple[int, str] = (423, "locked") if locked else (403, "wrong_password")
    assert (response.status_code, response.json()["reason"]) == expected
    assert fake_toss.paths == []
    assert ip_status(client) == NOT_CHECKED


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


def test_one_accounts_result_is_not_anothers(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    jiho: TestClient = connected_client(logged_in, "jiho")
    mina: TestClient = connected_client(logged_in, "mina")

    check_ip(jiho)

    assert ip_status(jiho)["allowed"] is True
    assert ip_status(mina) == NOT_CHECKED


def test_only_read_only_paths_are_called(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    check_ip(connected_client(logged_in))

    assert set(fake_toss.paths) <= READ_ONLY_PATHS
    assert "/ip" in fake_toss.paths


def test_no_response_reveals_the_toss_key(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = connected_client(logged_in)
    responses: list[Response] = [check_ip(client), check_ip(client, WRONG_PASSWORD)]
    fake_toss.valid_keys = set()
    responses.append(check_ip(client))

    for text in [r.text for r in responses]:
        assert FAKE_CLIENT_SECRET not in text
        assert FAKE_CLIENT_ID not in text


def test_openapi_declares_refusals_for_ip_check(client: TestClient) -> None:
    paths: dict[str, dict[str, dict[str, dict[str, object]]]] = client.get("/openapi.json").json()[
        "paths"
    ]

    responses: dict[str, object] = paths["/api/connection/ip-check"]["post"]["responses"]
    assert {"401", "403", "409", "422", "423", "502"} <= set(responses)
