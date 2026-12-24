from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.accounts.session_toss import forget_all_session_toss
from tests.conftest import MINA_CLIENT_ID, MINA_PASSWORD, MINA_SECRET
from tests.fake_dart import FakeDart
from tests.fake_toss import FAKE_CLIENT_ID, FakeToss


def read_name(client: TestClient, stock_code: str = "068270") -> Response:
    return client.get(f"/api/stocks/{stock_code}/name")


@pytest.mark.parametrize(("stock_code", "name"), [("005935", "삼성전자우"), ("009150", "삼성전기")])
def test_common_and_preferred_stocks_have_their_own_names_from_toss(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, stock_code: str, name: str
) -> None:
    fake_toss.stock_names[stock_code] = name

    response: Response = read_name(toss_connected(), stock_code)

    assert (response.status_code, response.json()) == (200, {"name": name, "missing": []})


def test_a_stock_unknown_to_toss_has_no_name_with_the_reason(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    assert read_name(toss_connected(), "999999").json() == {
        "name": None,
        "missing": [{"item": "name", "reason": "stock_not_found"}],
    }


def test_a_failed_name_is_not_filled_from_dart(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_toss.stocks_failure = (500, "internal-error")

    assert read_name(toss_connected()).json() == {
        "name": None,
        "missing": [{"item": "name", "reason": "unreachable"}],
    }
    assert fake_dart.requests == []


def test_the_name_needs_a_login(client: TestClient) -> None:
    assert read_name(client).status_code == 401


def test_without_a_toss_key_the_name_is_refused(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    response: Response = read_name(logged_in())

    assert (response.status_code, response.json()) == (409, {"reason": "no_toss_key"})


def test_after_restart_the_name_is_refused_until_logging_in_again(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    forget_all_session_toss()

    response: Response = read_name(client)

    assert (response.status_code, response.json()) == (409, {"reason": "toss_key_locked"})


def test_another_accounts_key_is_not_used_for_the_name(
    toss_connected: Callable[..., TestClient],
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
) -> None:
    toss_connected()
    other: TestClient = logged_in("mina")
    fake_toss.paths.clear()

    assert read_name(other).status_code == 409
    assert fake_toss.paths == []


def test_each_account_reads_the_name_with_its_own_key(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    jiho: TestClient = toss_connected()
    mina: TestClient = toss_connected("mina", MINA_PASSWORD, MINA_CLIENT_ID, MINA_SECRET)

    read_name(mina)
    read_name(jiho)

    assert fake_toss.stocks_callers == [MINA_CLIENT_ID, FAKE_CLIENT_ID]
