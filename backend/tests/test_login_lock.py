from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Annotated

import pytest
import time_machine
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.accounts import service
from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.accounts.service import (
    Account,
    AccountLocked,
    to_account,
    verify_account_password,
)
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.api.auth import require_account
from tests.conftest import TEST_PASSWORD, WRONG_PASSWORD, log_in, new_client


@pytest.fixture
def clock() -> Iterator[time_machine.Traveller]:
    with time_machine.travel("2026-12-09 09:00 +0900", tick=False) as traveller:
        yield traveller


def fail_logins(client: TestClient, times: int, login_id: str = "jiho") -> None:
    for _ in range(times):
        assert log_in(client, login_id, WRONG_PASSWORD).status_code == 401


def test_sixth_attempt_is_locked_even_with_the_right_password(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 5)

    response: Response = log_in(client, password=TEST_PASSWORD)

    assert response.status_code == 423
    assert response.json() == {"reason": "locked", "retry_after_seconds": 600}


def test_lock_ends_after_10_minutes(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 5)

    clock.shift(timedelta(minutes=9, seconds=59))
    assert log_in(client, password=TEST_PASSWORD).status_code == 423
    clock.shift(timedelta(seconds=1))
    assert log_in(client, password=TEST_PASSWORD).status_code == 200


def test_success_resets_the_count(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 4)
    assert log_in(client, password=TEST_PASSWORD).status_code == 200

    fail_logins(client, 4)

    assert log_in(client, password=TEST_PASSWORD).status_code == 200


def test_attempts_while_locked_do_not_extend_the_lock(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 5)

    clock.shift(timedelta(minutes=5))
    assert log_in(client, password=WRONG_PASSWORD).status_code == 423
    assert log_in(client, password=TEST_PASSWORD).json()["retry_after_seconds"] == 300
    clock.shift(timedelta(minutes=5))

    assert log_in(client, password=TEST_PASSWORD).status_code == 200


def test_count_restarts_from_zero_after_the_lock_ends(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 5)
    clock.shift(timedelta(minutes=10))

    fail_logins(client, 4)

    assert log_in(client, password=TEST_PASSWORD).status_code == 200


def test_unknown_login_id_is_never_locked(client: TestClient) -> None:
    for _ in range(10):
        response: Response = log_in(client, password=WRONG_PASSWORD, login_id="nobody")
        assert response.status_code == 401
        assert response.json() == {"reason": "wrong_credentials"}


def test_lock_survives_server_restart(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    fail_logins(client, 5)

    restarted: TestClient = TestClient(create_app(), client=("127.0.0.1", 50000))

    assert log_in(restarted, password=TEST_PASSWORD).status_code == 423


def test_lock_is_per_account(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    make_account("jiho")
    make_account("mina")
    fail_logins(client, 5)

    assert log_in(client, password=TEST_PASSWORD, login_id="mina").status_code == 200


def test_verify_account_password_counts_and_locks_on_the_fifth_miss(
    make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    account: Account = to_account(make_account("jiho"))
    for _ in range(5):
        assert verify_account_password(account, WRONG_PASSWORD) is False

    with pytest.raises(AccountLocked) as locked:
        verify_account_password(account, TEST_PASSWORD)

    assert locked.value.retry_after_seconds == 600


def test_current_password_misses_and_login_misses_share_one_count(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    account: Account = to_account(make_account("jiho"))
    fail_logins(client, 3)
    assert verify_account_password(account, WRONG_PASSWORD) is False
    assert verify_account_password(account, WRONG_PASSWORD) is False

    assert log_in(client, password=TEST_PASSWORD).status_code == 423


def test_current_password_route_of_a_locked_account_answers_423(
    make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    """현재 비밀번호를 받는 경로(#8, #9)가 AccountLocked 를 그대로 던지면 앱이 423 으로 바꾼다."""
    app: FastAPI = create_app()

    @app.post("/test-only/current-password")
    def check(account: Annotated[Account, Depends(require_account)]) -> bool:
        return verify_account_password(account, TEST_PASSWORD)

    # 빌드한 화면이 "/" 에 붙어 있으면 그 뒤에 더한 경로에 닿지 않으므로 맨 앞으로 옮긴다.
    app.router.routes.insert(0, app.router.routes.pop())
    client: TestClient = TestClient(app, client=("127.0.0.1", 50000))
    assert (
        log_in(client, password=TEST_PASSWORD, login_id=make_account("jiho").login_id).status_code
        == 200
    )
    fail_logins(client, 5)

    response: Response = client.post("/test-only/current-password")

    assert response.status_code == 423
    assert response.json() == {"reason": "locked", "retry_after_seconds": 600}


def test_concurrent_misses_lock_on_exactly_the_fifth(
    make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    """동시에 온 틀린 시도가 횟수를 덮어쓰면 5번보다 많은 시도가 비밀번호 비교까지 간다."""
    make_account("jiho")
    clients: list[TestClient] = [new_client() for _ in range(10)]

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses: list[int] = list(
            pool.map(lambda c: log_in(c, password=WRONG_PASSWORD).status_code, clients)
        )

    assert sorted(statuses) == [401] * 5 + [423] * 5


def test_misses_on_one_account_leave_the_other_accounts_count_alone(
    client: TestClient, make_account: Callable[..., AccountRow], clock: time_machine.Traveller
) -> None:
    jiho: Account = to_account(make_account("jiho"))
    make_account("mina")
    fail_logins(client, 4, login_id="mina")

    for _ in range(5):
        assert verify_account_password(jiho, WRONG_PASSWORD) is False
    with pytest.raises(AccountLocked):
        verify_account_password(jiho, TEST_PASSWORD)
    fail_logins(client, 1, login_id="mina")

    assert log_in(client, password=TEST_PASSWORD, login_id="mina").status_code == 423


def test_attempts_while_locked_are_neither_compared_nor_counted(
    client: TestClient,
    make_account: Callable[..., AccountRow],
    clock: time_machine.Traveller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    make_account("jiho")
    fail_logins(client, 5)
    compared: list[str] = []
    real_matches: Callable[[str, str], bool] = service.password_matches
    monkeypatch.setattr(
        service, "password_matches", lambda h, p: compared.append(p) or real_matches(h, p)
    )

    for _ in range(3):
        assert log_in(client, password=WRONG_PASSWORD).status_code == 423
    clock.shift(timedelta(minutes=10))
    fail_logins(client, 4)

    assert compared == [WRONG_PASSWORD] * 4
    assert log_in(client, password=TEST_PASSWORD).status_code == 200


def test_lock_does_not_end_existing_sessions(
    logged_in: Callable[..., TestClient], clock: time_machine.Traveller
) -> None:
    session: TestClient = logged_in()
    fail_logins(new_client(), 5)

    assert session.get("/api/auth/me").status_code == 200
