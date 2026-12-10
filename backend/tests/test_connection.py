import logging
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow, AccountSecretRow
from krx_trade_scenario.api.app import create_app
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.notify.telegram import (
    TEST_MESSAGE,
    TelegramMissing,
    send_telegram_to_account,
)
from tests.fake_telegram import (
    ANOTHER_BOT_TOKEN,
    ANOTHER_CHAT_ID,
    FAKE_BOT_TOKEN,
    FAKE_CHAT_ID,
    FakeTelegram,
    ReceivedMessage,
    closed_port_url,
)

NOT_CONNECTED: dict[str, object] = {
    "toss": {"connected": False, "brokerage_account": None},
    "telegram": {"connected": False},
    "ip": {"address": None, "allowed": None, "checked_at": None},
}


def save_telegram(client: TestClient, bot_token: str, chat_id: str) -> Response:
    return client.put("/api/connection/telegram", json={"bot_token": bot_token, "chat_id": chat_id})


def telegram_connected(client: TestClient) -> bool:
    return client.get("/api/connection").json()["telegram"]["connected"]


def stored_telegram(db: Session) -> list[bytes | None]:
    db.expire_all()
    return list(db.scalars(select(AccountSecretRow.telegram_encrypted)))


def account_id(db: Session, login_id: str) -> int:
    return db.scalars(select(AccountRow.id).where(AccountRow.login_id == login_id)).one()


def test_connection_requires_login(client: TestClient) -> None:
    assert client.get("/api/connection").status_code == 401
    assert save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID).status_code == 401


def test_new_account_has_nothing_connected(logged_in: Callable[..., TestClient]) -> None:
    response: Response = logged_in().get("/api/connection")

    assert response.status_code == 200
    assert response.json() == NOT_CONNECTED


def test_saving_telegram_sends_a_test_message_and_connects(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram
) -> None:
    client: TestClient = logged_in()

    response: Response = save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    assert response.status_code == 200
    assert fake_telegram.received == [ReceivedMessage(FAKE_BOT_TOKEN, FAKE_CHAT_ID, TEST_MESSAGE)]
    assert telegram_connected(client) is True


def test_saving_again_replaces_the_destination(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, db: Session
) -> None:
    client: TestClient = logged_in()
    save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    assert save_telegram(client, ANOTHER_BOT_TOKEN, ANOTHER_CHAT_ID).status_code == 200
    send_telegram_to_account(db, account_id(db, "jiho"), "교체 확인")

    assert fake_telegram.received[-1] == ReceivedMessage(
        ANOTHER_BOT_TOKEN, ANOTHER_CHAT_ID, "교체 확인"
    )
    assert len(stored_telegram(db)) == 1


FAILURES: list[tuple[str, str, int, str]] = [
    ("999:rejected-token", FAKE_CHAT_ID, 422, "invalid_token"),
    ("not a telegram token/../x", FAKE_CHAT_ID, 422, "invalid_token"),
    (FAKE_BOT_TOKEN, "000000", 422, "chat_not_found"),
]


@pytest.mark.parametrize(("bot_token", "chat_id", "status", "reason"), FAILURES)
def test_refused_test_message_saves_nothing(
    logged_in: Callable[..., TestClient],
    fake_telegram: FakeTelegram,
    db: Session,
    bot_token: str,
    chat_id: str,
    status: int,
    reason: str,
) -> None:
    client: TestClient = logged_in()

    response: Response = save_telegram(client, bot_token, chat_id)

    assert response.status_code == status
    assert response.json() == {"reason": reason}
    assert fake_telegram.received == []
    assert telegram_connected(client) is False
    assert stored_telegram(db) == []


@pytest.mark.parametrize(("bot_token", "chat_id", "status", "reason"), FAILURES)
def test_failed_replacement_keeps_the_previous_destination(
    logged_in: Callable[..., TestClient],
    fake_telegram: FakeTelegram,
    db: Session,
    bot_token: str,
    chat_id: str,
    status: int,
    reason: str,
) -> None:
    client: TestClient = logged_in()
    save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID)
    before: list[bytes | None] = stored_telegram(db)

    assert save_telegram(client, bot_token, chat_id).json() == {"reason": reason}

    assert stored_telegram(db) == before
    assert telegram_connected(client) is True


def test_unreachable_telegram_is_502_and_keeps_the_previous_destination(
    logged_in: Callable[..., TestClient],
    fake_telegram: FakeTelegram,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client: TestClient = logged_in()
    save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID)
    before: list[bytes | None] = stored_telegram(db)
    monkeypatch.setenv("KRX_TELEGRAM_BASE_URL", closed_port_url())
    get_settings.cache_clear()

    response: Response = save_telegram(client, ANOTHER_BOT_TOKEN, ANOTHER_CHAT_ID)

    assert response.status_code == 502
    assert response.json() == {"reason": "unreachable"}
    assert stored_telegram(db) == before


def test_unreachable_telegram_on_first_save_saves_nothing(
    logged_in: Callable[..., TestClient], db: Session
) -> None:
    client: TestClient = logged_in()

    assert save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID).status_code == 502
    assert stored_telegram(db) == []


def test_empty_fields_are_rejected_without_calling_telegram(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram
) -> None:
    client: TestClient = logged_in()

    assert save_telegram(client, " ", FAKE_CHAT_ID).status_code == 422
    assert save_telegram(client, FAKE_BOT_TOKEN, "").status_code == 422
    assert fake_telegram.received == []


def test_database_keeps_only_encrypted_telegram_values(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, db: Session
) -> None:
    save_telegram(logged_in(), FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    [sealed] = stored_telegram(db)

    assert sealed is not None
    assert FAKE_BOT_TOKEN.encode() not in sealed
    assert FAKE_CHAT_ID.encode() not in sealed


def send_every_kind_of_request(client: TestClient, fake: FakeTelegram) -> list[Response]:
    """성공, 조회, 실패 이유마다 하나, 모양이 틀린 요청까지 모두 보낸다."""
    responses: list[Response] = [
        save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID),
        client.get("/api/connection"),
        save_telegram(client, "999:rejected-token", FAKE_CHAT_ID),
        save_telegram(client, FAKE_BOT_TOKEN, "000000"),
        client.put("/api/connection/telegram", json={"bot_token": FAKE_BOT_TOKEN}),
        client.put("/api/connection/telegram", json={"bot_token": [FAKE_BOT_TOKEN], "chat_id": 1}),
    ]
    fake.forced_status = 500
    return [*responses, save_telegram(client, FAKE_BOT_TOKEN, FAKE_CHAT_ID)]


def test_no_response_or_log_reveals_the_saved_values(
    logged_in: Callable[..., TestClient],
    fake_telegram: FakeTelegram,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client: TestClient = logged_in()
    caplog.set_level(logging.DEBUG)
    # 테스트 저장소를 만든 Alembic 의 fileConfig 가 기존 로거를 꺼 두므로 다시 켠다.
    for name in ("httpx", "httpcore"):
        monkeypatch.setattr(logging.getLogger(name), "disabled", False)

    responses: list[Response] = send_every_kind_of_request(client, fake_telegram)

    for text in [r.text for r in responses] + [caplog.text]:
        assert FAKE_BOT_TOKEN not in text
        assert "rejected-token" not in text
        assert FAKE_CHAT_ID not in text


def test_one_accounts_telegram_is_not_anothers(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, db: Session
) -> None:
    jiho: TestClient = logged_in("jiho")
    mina: TestClient = logged_in("mina")

    save_telegram(jiho, FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    assert telegram_connected(jiho) is True
    assert telegram_connected(mina) is False
    with pytest.raises(TelegramMissing):
        send_telegram_to_account(db, account_id(db, "mina"), "보내지면 안 됨")


def test_saved_destination_is_used_to_send_to_the_account(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, db: Session
) -> None:
    save_telegram(logged_in(), FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    send_telegram_to_account(db, account_id(db, "jiho"), "알림 시험")

    assert fake_telegram.received[-1] == ReceivedMessage(FAKE_BOT_TOKEN, FAKE_CHAT_ID, "알림 시험")


@pytest.mark.parametrize(
    ("telegram_status", "status", "reason"),
    [
        (404, 422, "invalid_token"),
        (403, 422, "chat_not_found"),
        (429, 502, "unreachable"),
        (500, 502, "unreachable"),
    ],
)
def test_rarer_telegram_answers_are_read_as_reasons_and_save_nothing(
    logged_in: Callable[..., TestClient],
    fake_telegram: FakeTelegram,
    db: Session,
    telegram_status: int,
    status: int,
    reason: str,
) -> None:
    fake_telegram.forced_status = telegram_status

    response: Response = save_telegram(logged_in(), FAKE_BOT_TOKEN, FAKE_CHAT_ID)

    assert (response.status_code, response.json()) == (status, {"reason": reason})
    assert stored_telegram(db) == []


@pytest.mark.parametrize(
    "body",
    [
        {"bot_token": FAKE_BOT_TOKEN},
        {"bot_token": [FAKE_BOT_TOKEN], "chat_id": FAKE_CHAT_ID},
        {"bot_token": FAKE_BOT_TOKEN, "chat_id": {"id": FAKE_CHAT_ID}},
    ],
)
def test_malformed_request_is_refused_without_echoing_the_input(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, body: dict[str, object]
) -> None:
    response: Response = logged_in().put("/api/connection/telegram", json=body)

    assert response.status_code == 422
    assert response.json() == {"reason": "invalid_request"}
    assert fake_telegram.received == []


def test_each_account_sends_to_its_own_destination(
    logged_in: Callable[..., TestClient], fake_telegram: FakeTelegram, db: Session
) -> None:
    save_telegram(logged_in("jiho"), FAKE_BOT_TOKEN, FAKE_CHAT_ID)
    mina: TestClient = logged_in("mina")
    save_telegram(mina, ANOTHER_BOT_TOKEN, ANOTHER_CHAT_ID)
    save_telegram(mina, ANOTHER_BOT_TOKEN, FAKE_CHAT_ID)

    send_telegram_to_account(db, account_id(db, "jiho"), "지호에게")
    send_telegram_to_account(db, account_id(db, "mina"), "미나에게")

    assert fake_telegram.received[-2:] == [
        ReceivedMessage(FAKE_BOT_TOKEN, FAKE_CHAT_ID, "지호에게"),
        ReceivedMessage(ANOTHER_BOT_TOKEN, FAKE_CHAT_ID, "미나에게"),
    ]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("", "https://api.telegram.org"),
        ("  ", "https://api.telegram.org"),
        ("http://127.0.0.1:9/", "http://127.0.0.1:9"),
    ],
)
def test_blank_telegram_base_url_means_real_telegram(
    monkeypatch: pytest.MonkeyPatch, value: str, expected: str
) -> None:
    monkeypatch.setenv("KRX_TELEGRAM_BASE_URL", value)
    get_settings.cache_clear()

    assert get_settings().telegram_base_url == expected


def test_openapi_declares_refusals_for_telegram_save() -> None:
    responses: dict[str, dict[str, object]] = create_app().openapi()["paths"][
        "/api/connection/telegram"
    ]["put"]["responses"]

    for status in ("401", "403", "422", "502"):
        assert "Refusal" in str(responses[status]), status
