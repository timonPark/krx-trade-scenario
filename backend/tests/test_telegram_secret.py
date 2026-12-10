import pytest
from cryptography.exceptions import InvalidTag

from krx_trade_scenario.accounts.secrets import (
    TelegramDestination,
    decrypt_telegram_destination,
    encrypt_telegram_destination,
)
from krx_trade_scenario.config import get_settings
from tests.fake_telegram import FAKE_BOT_TOKEN, FAKE_CHAT_ID

DESTINATION: TelegramDestination = TelegramDestination(
    bot_token=FAKE_BOT_TOKEN, chat_id=FAKE_CHAT_ID
)


def test_encrypted_destination_decrypts_to_the_same_values() -> None:
    sealed: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)

    assert decrypt_telegram_destination(sealed, account_id=1) == DESTINATION


def test_encrypted_bytes_do_not_contain_the_original_values() -> None:
    sealed: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)

    assert FAKE_BOT_TOKEN.encode() not in sealed
    assert FAKE_CHAT_ID.encode() not in sealed


def test_same_destination_encrypts_differently_each_time() -> None:
    first: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)
    second: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)

    assert first != second


def test_destination_sealed_for_one_account_does_not_open_for_another() -> None:
    sealed: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)

    with pytest.raises(InvalidTag):
        decrypt_telegram_destination(sealed, account_id=2)


def test_destination_does_not_open_with_another_server_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sealed: bytes = encrypt_telegram_destination(DESTINATION, account_id=1)
    monkeypatch.setenv("KRX_TELEGRAM_KEY", "another-telegram-key-0123456789abcdef")
    get_settings.cache_clear()

    with pytest.raises(InvalidTag):
        decrypt_telegram_destination(sealed, account_id=1)


@pytest.mark.parametrize("key", ["", "too-short-key"])
def test_encryption_refuses_to_work_without_a_usable_server_key(
    monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    monkeypatch.setenv("KRX_TELEGRAM_KEY", key)
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="KRX_TELEGRAM_KEY"):
        encrypt_telegram_destination(DESTINATION, account_id=1)
