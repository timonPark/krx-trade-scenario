import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow, AccountSecretRow
from krx_trade_scenario.accounts.secrets import TelegramDestination, save_telegram_destination
from krx_trade_scenario.accounts.service import Account, to_account
from krx_trade_scenario.accounts.toss_key import (
    TossKeyMissing,
    UnlockedToss,
    WrongPassword,
    unlock_toss_key,
)
from tests.conftest import TEST_PASSWORD
from tests.fake_telegram import FAKE_BOT_TOKEN, FAKE_CHAT_ID
from tests.fake_toss import (
    FAKE_ACCESS_TOKEN,
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FIRST_ACCOUNT_NO,
    SECOND_ACCOUNT_NO,
    FakeToss,
    toss_account,
)

WRONG_PASSWORD: str = "틀린-비밀번호-0000"
FIRST_MASKED: str = "*******8901"
SECOND_MASKED: str = "*******2109"
# 이 이슈가 부르는 토스 경로는 이 둘뿐이다. 주문 API 는 부르지 않는다.
READ_ONLY_PATHS: set[str] = {"/oauth2/token", "/api/v1/accounts"}


def toss_body(password: str = TEST_PASSWORD, secret: str = FAKE_CLIENT_SECRET) -> dict[str, str]:
    return {"client_id": FAKE_CLIENT_ID, "client_secret": secret, "password": password}


def list_accounts(client: TestClient, password: str = TEST_PASSWORD) -> Response:
    return client.post("/api/connection/toss/accounts", json=toss_body(password))


def save_toss(
    client: TestClient,
    account_ref: str = "1",
    password: str = TEST_PASSWORD,
    secret: str = FAKE_CLIENT_SECRET,
) -> Response:
    return client.put(
        "/api/connection/toss", json={**toss_body(password, secret), "account_ref": account_ref}
    )


def toss_status(client: TestClient) -> dict[str, object]:
    return client.get("/api/connection").json()["toss"]


def stored_secrets(db: Session) -> list[AccountSecretRow]:
    db.expire_all()
    return list(db.scalars(select(AccountSecretRow).order_by(AccountSecretRow.account_id)))


def find_account(db: Session, login_id: str) -> AccountRow:
    return db.scalars(select(AccountRow).where(AccountRow.login_id == login_id)).one()


def lock(db: Session, login_id: str) -> None:
    find_account(db, login_id).locked_until = datetime.now(UTC) + timedelta(minutes=10)
    db.commit()


def test_toss_paths_require_login(client: TestClient) -> None:
    assert list_accounts(client).status_code == 401
    assert save_toss(client).status_code == 401


def test_account_list_comes_back_masked_and_saves_nothing(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]

    response: Response = list_accounts(logged_in())

    assert response.status_code == 200
    assert response.json() == {
        "accounts": [
            {"account_ref": "1", "brokerage_account": FIRST_MASKED, "kind": "BROKERAGE"},
            {"account_ref": "3", "brokerage_account": SECOND_MASKED, "kind": "BROKERAGE"},
        ]
    }
    assert stored_secrets(db) == []


def test_saving_connects_with_the_chosen_account(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]
    client: TestClient = logged_in()

    response: Response = save_toss(client, account_ref="3")

    assert response.status_code == 200
    assert response.json() == {"connected": True, "brokerage_account": SECOND_MASKED}
    assert toss_status(client) == {"connected": True, "brokerage_account": SECOND_MASKED}


def test_saving_again_replaces_the_key_and_account(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]
    client: TestClient = logged_in()
    save_toss(client, account_ref="1")
    first_salt: bytes | None = stored_secrets(db)[0].salt

    save_toss(client, account_ref="3")

    assert toss_status(client) == {"connected": True, "brokerage_account": SECOND_MASKED}
    assert stored_secrets(db)[0].salt != first_salt


@pytest.mark.parametrize("call", [list_accounts, save_toss])
def test_wrong_password_is_403_and_toss_is_not_called(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    call: Callable[..., Response],
) -> None:
    client: TestClient = logged_in()

    response: Response = call(client, password=WRONG_PASSWORD)

    assert response.status_code == 403
    assert response.json() == {"reason": "wrong_password"}
    assert fake_toss.paths == []
    assert stored_secrets(db) == []
    assert find_account(db, "jiho").failed_logins == 1


@pytest.mark.parametrize("call", [list_accounts, save_toss])
def test_locked_account_is_423_on_both_paths(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    call: Callable[..., Response],
) -> None:
    client: TestClient = logged_in()
    lock(db, "jiho")

    response: Response = call(client)

    assert response.status_code == 423
    assert response.json()["reason"] == "locked"
    assert fake_toss.paths == []


def refuse_key(fake: FakeToss) -> None:
    fake.valid_keys = set()


def refuse_ip(fake: FakeToss) -> None:
    fake.ip_refused_at = "token"


def remove_accounts(fake: FakeToss) -> None:
    fake.accounts = []


def stop_answering(fake: FakeToss) -> None:
    fake.forced_status = 503


@pytest.mark.parametrize(
    ("break_toss", "status", "reason"),
    [
        (refuse_key, 422, "invalid_key"),
        (refuse_ip, 422, "ip_not_allowed"),
        (remove_accounts, 422, "no_account"),
        (stop_answering, 502, "unreachable"),
    ],
)
def test_toss_failures_keep_the_previous_connection(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    break_toss: Callable[[FakeToss], None],
    status: int,
    reason: str,
) -> None:
    client: TestClient = logged_in()
    save_toss(client)
    before: bytes | None = stored_secrets(db)[0].toss_key_encrypted
    break_toss(fake_toss)

    responses: list[Response] = [list_accounts(client), save_toss(client)]

    assert [(r.status_code, r.json()) for r in responses] == [(status, {"reason": reason})] * 2
    assert stored_secrets(db)[0].toss_key_encrypted == before
    assert toss_status(client) == {"connected": True, "brokerage_account": FIRST_MASKED}


def test_unreachable_toss_on_first_save_saves_nothing(
    logged_in: Callable[..., TestClient], db: Session
) -> None:
    response: Response = save_toss(logged_in())

    assert (response.status_code, response.json()) == (502, {"reason": "unreachable"})
    assert stored_secrets(db) == []


def test_account_not_in_the_toss_list_is_refused(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    response: Response = save_toss(logged_in(), account_ref="7")

    assert (response.status_code, response.json()) == (422, {"reason": "unknown_account"})
    assert stored_secrets(db) == []


def test_database_keeps_no_original_value_and_a_salt_per_account(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    save_toss(logged_in("jiho"))
    save_toss(logged_in("mina"))

    rows: list[AccountSecretRow] = stored_secrets(db)
    stored: bytes = b"".join(
        (row.toss_key_encrypted or b"") + (row.toss_data_key_wrapped or b"") for row in rows
    )
    assert FAKE_CLIENT_ID.encode() not in stored
    assert FAKE_CLIENT_SECRET.encode() not in stored
    assert [row.brokerage_account for row in rows] == [FIRST_MASKED, FIRST_MASKED]
    assert rows[0].salt != rows[1].salt


def lock_client_account(client: TestClient) -> None:
    """요청 도구가 로그인한 계정을 다섯 번 틀려 잠근다."""
    for _ in range(5):
        save_toss(client, password=WRONG_PASSWORD)


def send_every_kind_of_toss_request(client: TestClient, fake: FakeToss) -> list[Response]:
    responses: list[Response] = [list_accounts(client), save_toss(client)]
    responses.append(client.get("/api/connection"))
    responses.append(save_toss(client, password=WRONG_PASSWORD))
    responses.append(save_toss(client, secret="rejected-secret"))
    responses.append(save_toss(client, account_ref="7"))
    lock_client_account(client)
    responses.append(list_accounts(client))
    responses.append(client.put("/api/connection/toss", json={"client_secret": "rejected-secret"}))
    fake.ip_refused_at = "accounts"
    responses.append(list_accounts(client))
    return responses


def test_no_response_or_log_reveals_the_key_or_account_number(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client: TestClient = logged_in()
    caplog.set_level(logging.DEBUG)

    responses: list[Response] = send_every_kind_of_toss_request(client, fake_toss)

    for text in [r.text for r in responses] + [caplog.text]:
        assert FAKE_CLIENT_SECRET not in text
        assert "rejected-secret" not in text
        assert FAKE_CLIENT_ID not in text
        assert FAKE_ACCESS_TOKEN not in text
        assert FIRST_ACCOUNT_NO not in text


def test_one_accounts_toss_connection_is_not_anothers(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    jiho: TestClient = logged_in("jiho")
    mina: TestClient = logged_in("mina")

    save_toss(jiho)

    assert toss_status(jiho)["connected"] is True
    assert toss_status(mina) == {"connected": False, "brokerage_account": None}


def test_only_read_only_toss_paths_are_called(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = logged_in()
    list_accounts(client)
    save_toss(client)

    assert set(fake_toss.paths) <= READ_ONLY_PATHS


def test_saved_key_unlocks_with_the_password(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]
    save_toss(logged_in(), account_ref="3")
    account: Account = to_account(find_account(db, "jiho"))

    unlocked: UnlockedToss = unlock_toss_key(account, TEST_PASSWORD)

    assert (unlocked.key.client_id, unlocked.key.client_secret) == (
        FAKE_CLIENT_ID,
        FAKE_CLIENT_SECRET,
    )
    assert unlocked.account_seq == 3
    with pytest.raises(WrongPassword):
        unlock_toss_key(account, WRONG_PASSWORD)


def test_unlocking_without_a_saved_key_says_it_is_missing(
    logged_in: Callable[..., TestClient], db: Session
) -> None:
    logged_in()

    with pytest.raises(TossKeyMissing):
        unlock_toss_key(to_account(find_account(db, "jiho")), TEST_PASSWORD)


def test_openapi_declares_refusals_for_toss_paths(client: TestClient) -> None:
    paths: dict[str, dict[str, dict[str, dict[str, object]]]] = client.get("/openapi.json").json()[
        "paths"
    ]

    for path, method in [
        ("/api/connection/toss/accounts", "post"),
        ("/api/connection/toss", "put"),
    ]:
        responses: dict[str, object] = paths[path][method]["responses"]
        assert {"401", "403", "422", "423", "502"} <= set(responses)


@pytest.mark.parametrize(
    "failing_save",
    [
        {"password": WRONG_PASSWORD},
        {"account_ref": "7"},
    ],
)
def test_wrong_password_or_unknown_account_keeps_the_previous_connection(
    logged_in: Callable[..., TestClient],
    fake_toss: FakeToss,
    db: Session,
    failing_save: dict[str, str],
) -> None:
    client: TestClient = logged_in()
    save_toss(client)
    before: AccountSecretRow = stored_secrets(db)[0]
    saved: tuple[bytes | None, bytes | None] = (before.toss_key_encrypted, before.salt)

    assert save_toss(client, **failing_save).status_code in (403, 422)

    after: AccountSecretRow = stored_secrets(db)[0]
    assert (after.toss_key_encrypted, after.salt) == saved
    assert toss_status(client) == {"connected": True, "brokerage_account": FIRST_MASKED}


def test_another_account_cannot_unlock_a_key_it_did_not_save(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    save_toss(logged_in("jiho"))
    logged_in("mina")

    with pytest.raises(TossKeyMissing):
        unlock_toss_key(to_account(find_account(db, "mina")), TEST_PASSWORD)


def test_replacing_with_a_new_key_unlocks_the_new_key_and_account(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    fake_toss.valid_keys.add((FAKE_CLIENT_ID, "new-secret-0123"))
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]
    client: TestClient = logged_in()
    save_toss(client, account_ref="1")

    save_toss(client, account_ref="3", secret="new-secret-0123")

    unlocked: UnlockedToss = unlock_toss_key(to_account(find_account(db, "jiho")), TEST_PASSWORD)
    assert (unlocked.key.client_secret, unlocked.account_seq) == ("new-secret-0123", 3)


def test_saving_toss_keeps_the_telegram_destination(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    client: TestClient = logged_in()
    jiho_id: int = find_account(db, "jiho").id
    save_telegram_destination(
        db, jiho_id, TelegramDestination(bot_token=FAKE_BOT_TOKEN, chat_id=FAKE_CHAT_ID)
    )

    save_toss(client)

    assert client.get("/api/connection").json()["telegram"] == {"connected": True}


def test_list_then_save_passes_the_one_per_second_account_limit(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    fake_toss.accounts_rate_limited = True
    client: TestClient = logged_in()

    assert list_accounts(client).status_code == 200
    assert save_toss(client).status_code == 200


def test_unlocked_toss_repr_does_not_show_the_key(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    save_toss(logged_in())

    unlocked: UnlockedToss = unlock_toss_key(to_account(find_account(db, "jiho")), TEST_PASSWORD)

    assert FAKE_CLIENT_SECRET not in repr(unlocked)
    assert FAKE_CLIENT_ID not in repr(unlocked)


def test_partly_stored_key_is_treated_as_missing(
    logged_in: Callable[..., TestClient], fake_toss: FakeToss, db: Session
) -> None:
    save_toss(logged_in())
    stored_secrets(db)[0].toss_account_seq = None
    db.commit()

    with pytest.raises(TossKeyMissing):
        unlock_toss_key(to_account(find_account(db, "jiho")), TEST_PASSWORD)
