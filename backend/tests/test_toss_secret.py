import pytest
from cryptography.exceptions import InvalidTag

from krx_trade_scenario.accounts.toss_key import (
    SealedTossKey,
    TossKey,
    open_toss_key,
    seal_toss_key,
)
from tests.fake_toss import FAKE_CLIENT_ID, FAKE_CLIENT_SECRET

KEY: TossKey = TossKey(client_id=FAKE_CLIENT_ID, client_secret=FAKE_CLIENT_SECRET)
PASSWORD: str = "테스트-비밀번호-1234"


def test_sealed_key_opens_with_the_same_password() -> None:
    sealed: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)

    assert open_toss_key(sealed, PASSWORD, account_id=1) == KEY


def test_sealed_key_does_not_open_with_another_password() -> None:
    sealed: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)

    with pytest.raises(InvalidTag):
        open_toss_key(sealed, "다른-비밀번호-5678", account_id=1)


def test_sealed_key_does_not_open_for_another_account() -> None:
    sealed: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)

    with pytest.raises(InvalidTag):
        open_toss_key(sealed, PASSWORD, account_id=2)


def test_sealed_bytes_do_not_contain_the_original_values() -> None:
    sealed: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)
    stored: bytes = sealed.key_encrypted + sealed.data_key_wrapped + sealed.salt

    assert FAKE_CLIENT_ID.encode() not in stored
    assert FAKE_CLIENT_SECRET.encode() not in stored
    assert PASSWORD.encode() not in stored


def test_each_sealing_uses_a_new_salt_and_data_key() -> None:
    first: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)
    second: SealedTossKey = seal_toss_key(KEY, PASSWORD, account_id=1)

    assert first.salt != second.salt
    assert first.data_key_wrapped != second.data_key_wrapped
    assert first.key_encrypted != second.key_encrypted


def test_key_repr_does_not_show_the_values() -> None:
    assert FAKE_CLIENT_ID not in repr(KEY)
    assert FAKE_CLIENT_SECRET not in repr(KEY)
