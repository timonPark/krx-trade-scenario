from collections.abc import Callable

import pytest

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.accounts.service import Account, to_account, verify_account_password
from krx_trade_scenario.accounts.sessions import session_key
from krx_trade_scenario.config import get_settings
from tests.conftest import TEST_PASSWORD


def test_verify_account_password_accepts_only_the_right_password(
    make_account: Callable[..., AccountRow],
) -> None:
    account: Account = to_account(make_account("jiho"))

    assert verify_account_password(account, TEST_PASSWORD) is True
    assert verify_account_password(account, "틀린-비밀번호-0000") is False


def test_verify_account_password_does_not_mix_accounts(
    make_account: Callable[..., AccountRow],
) -> None:
    jiho: Account = to_account(make_account("jiho", password="지호-비밀번호-1111"))
    mina: Account = to_account(make_account("mina", password="미나-비밀번호-2222"))

    assert verify_account_password(jiho, "미나-비밀번호-2222") is False
    assert verify_account_password(mina, "지호-비밀번호-1111") is False


@pytest.mark.parametrize("secret", ["", "too-short-secret"])
def test_session_key_refuses_to_work_without_a_usable_secret(
    monkeypatch: pytest.MonkeyPatch, secret: str
) -> None:
    monkeypatch.setenv("KRX_SESSION_SECRET", secret)
    get_settings.cache_clear()

    with pytest.raises(RuntimeError, match="KRX_SESSION_SECRET"):
        session_key("아무-토큰")
