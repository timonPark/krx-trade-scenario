import pytest

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.broker.toss import (
    IpCheckResult,
    TossAccount,
    check_ip_allowed,
    list_toss_accounts,
    mask_account_no,
)
from krx_trade_scenario.outbound import ServiceRefused
from tests.fake_toss import (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FAKE_PUBLIC_IP,
    FIRST_ACCOUNT_NO,
    SECOND_ACCOUNT_NO,
    FakeToss,
    toss_account,
)

KEY: TossKey = TossKey(client_id=FAKE_CLIENT_ID, client_secret=FAKE_CLIENT_SECRET)


def test_accounts_come_back_with_seq_number_and_kind(fake_toss: FakeToss) -> None:
    fake_toss.accounts = [toss_account(FIRST_ACCOUNT_NO, 1), toss_account(SECOND_ACCOUNT_NO, 3)]

    accounts: list[TossAccount] = list_toss_accounts(KEY)

    assert [(a.account_seq, a.account_no, a.kind) for a in accounts] == [
        (1, FIRST_ACCOUNT_NO, "BROKERAGE"),
        (3, SECOND_ACCOUNT_NO, "BROKERAGE"),
    ]
    assert fake_toss.paths == ["/oauth2/token", "/api/v1/accounts"]


def test_account_repr_does_not_show_the_unmasked_number(fake_toss: FakeToss) -> None:
    account: TossAccount = list_toss_accounts(KEY)[0]

    assert FIRST_ACCOUNT_NO not in repr(account)


def test_wrong_key_is_refused_as_invalid_key(fake_toss: FakeToss) -> None:
    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(TossKey(client_id=FAKE_CLIENT_ID, client_secret="틀린-비밀"))

    assert refused.value.reason == "invalid_key"
    assert fake_toss.paths == ["/oauth2/token"]


def test_refused_ip_is_refused_as_ip_not_allowed(fake_toss: FakeToss) -> None:
    fake_toss.ip_refused_at = "token"

    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(KEY)

    assert refused.value.reason == "ip_not_allowed"


def test_ip_refused_at_the_account_list_is_ip_not_allowed(fake_toss: FakeToss) -> None:
    fake_toss.ip_refused_at = "accounts"

    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(KEY)

    assert refused.value.reason == "ip_not_allowed"
    assert fake_toss.paths == ["/oauth2/token", "/api/v1/accounts"]


def test_empty_account_list_is_no_account(fake_toss: FakeToss) -> None:
    fake_toss.accounts = []

    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(KEY)

    assert refused.value.reason == "no_account"


def test_unreachable_toss_is_unreachable() -> None:
    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(KEY)

    assert refused.value.reason == "unreachable"


@pytest.mark.parametrize("status", [429, 500, 503])
def test_other_failures_are_unreachable(fake_toss: FakeToss, status: int) -> None:
    fake_toss.forced_status = status

    with pytest.raises(ServiceRefused) as refused:
        list_toss_accounts(KEY)

    assert refused.value.reason == "unreachable"


def test_masked_account_keeps_only_the_last_four_digits() -> None:
    assert mask_account_no(FIRST_ACCOUNT_NO) == "*******8901"


def test_rate_limited_account_list_is_called_once_more(fake_toss: FakeToss) -> None:
    fake_toss.accounts_rate_limited = True

    list_toss_accounts(KEY)
    accounts: list[TossAccount] = list_toss_accounts(KEY)

    assert [a.account_seq for a in accounts] == [1]
    assert fake_toss.paths.count("/api/v1/accounts") == 3


def test_ip_check_says_allowed_with_the_public_address(fake_toss: FakeToss) -> None:
    result: IpCheckResult = check_ip_allowed(KEY)

    assert result == IpCheckResult(allowed=True, address=FAKE_PUBLIC_IP)


@pytest.mark.parametrize("refused_at", ["token", "accounts"])
def test_ip_check_says_refused_when_toss_refuses_the_ip(
    fake_toss: FakeToss, refused_at: str
) -> None:
    fake_toss.ip_refused_at = refused_at

    assert check_ip_allowed(KEY) == IpCheckResult(allowed=False, address=FAKE_PUBLIC_IP)


def test_ip_check_with_no_account_still_says_allowed(fake_toss: FakeToss) -> None:
    fake_toss.accounts = []

    assert check_ip_allowed(KEY).allowed is True


@pytest.mark.parametrize("public_ip", [None, "not-an-ip", "<html>"])
def test_ip_check_without_a_readable_public_address_has_no_address(
    fake_toss: FakeToss, public_ip: str | None
) -> None:
    fake_toss.public_ip = public_ip

    assert check_ip_allowed(KEY) == IpCheckResult(allowed=True, address=None)


def test_ip_check_with_a_rejected_key_raises_invalid_key(fake_toss: FakeToss) -> None:
    fake_toss.valid_keys = set()

    with pytest.raises(ServiceRefused) as refused:
        check_ip_allowed(KEY)

    assert refused.value.reason == "invalid_key"


def test_ip_check_without_reaching_toss_raises_unreachable(fake_toss: FakeToss) -> None:
    fake_toss.forced_status = 503

    with pytest.raises(ServiceRefused) as refused:
        check_ip_allowed(KEY)

    assert refused.value.reason == "unreachable"
