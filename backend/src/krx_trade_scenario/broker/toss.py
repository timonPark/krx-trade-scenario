"""토스증권 Open API 클라이언트: 토큰 발급, 계좌 목록, IP 허용 확인 (docs/toss-api.md 2~6장).

주문 API 는 이 모듈에 없다. 토스 키와 토큰, 가리지 않은 계좌번호가 로그·오류 메시지에 나오지 않게,
httpx 의 요청 로그를 막고 실패를 알릴 때 원래 예외를 잇지 않는다.
"""

import logging
from ipaddress import ip_address
import time
from dataclasses import dataclass, field
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.config import get_settings

REQUEST_TIMEOUT_SECONDS: float = 10.0
VISIBLE_DIGITS: int = 4
# 계좌 목록의 호출 한도는 초당 1회다 (docs/toss-api.md 3장). 넘으면 이만큼 기다려 한 번 더 부른다.
RATE_LIMIT_WAIT_SECONDS: float = 1.0
FailureReason = Literal["invalid_key", "ip_not_allowed", "no_account", "unreachable"]

_REQUEST_LOGGERS: tuple[str, ...] = ("httpx", "httpcore")
_logger_name: str
for _logger_name in _REQUEST_LOGGERS:
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


class TossRefused(Exception):
    """토스가 요청을 받지 않았거나 닿지 못했다. reason 으로 이유를 가린다."""

    def __init__(self, reason: FailureReason) -> None:
        super().__init__(reason)
        self.reason: FailureReason = reason


class TossUnreachable(Exception):
    """IP 를 확인하려 했지만 토스에 닿지 못했다."""


class TossKeyRejected(Exception):
    """IP 를 확인하려 했지만 토스가 저장된 키를 받지 않았다."""


@dataclass(frozen=True)
class IpCheckResult:
    """토스가 이 PC 의 IP 를 받는가와, 알아낸 공인 IP (알아내지 못하면 None)."""

    allowed: bool
    address: str | None


@dataclass(frozen=True)
class TossAccount:
    """토스의 계좌 하나. 가리지 않은 번호는 메모리에만 두고 repr 에도 보이지 않는다."""

    account_seq: int
    account_no: str = field(repr=False)
    kind: str


class TokenAnswer(BaseModel):
    access_token: str


class AccountItem(BaseModel):
    account_no: str = Field(alias="accountNo")
    account_seq: int = Field(alias="accountSeq")
    account_type: str = Field(alias="accountType")


class AccountsAnswer(BaseModel):
    result: list[AccountItem]


def mask_account_no(account_no: str) -> str:
    """뒤 4자리만 남기고 앞을 `*` 로 가린다."""
    hidden: int = max(len(account_no) - VISIBLE_DIGITS, 0)
    return "*" * hidden + account_no[hidden:]


def read_error_code(response: httpx.Response) -> str:
    """오류 본문의 코드. 토큰 발급은 `error` 가 문자열, 그 밖의 API 는 `error.code` 다."""
    try:
        body: object = response.json()
    except ValueError:
        return ""
    error: object = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict):
        return str(error.get("code", ""))
    return str(error or "")


def reason_for_token_failure(response: httpx.Response) -> FailureReason:
    if read_error_code(response) == "access_denied":
        return "ip_not_allowed"
    if response.status_code in (400, 401):
        return "invalid_key"
    return "unreachable"


def reason_for_accounts_failure(response: httpx.Response) -> FailureReason:
    if response.status_code == 403 and read_error_code(response) == "ip-not-allowed":
        return "ip_not_allowed"
    return "unreachable"


def send(
    method: str,
    path: str,
    form: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """토스에 요청 하나를 보낸다. 닿지 못하면 TossRefused("unreachable")."""
    url: str = f"{get_settings().toss_base_url}{path}"
    try:
        return httpx.request(
            method, url, data=form, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS
        )
    except httpx.HTTPError:
        raise TossRefused("unreachable") from None


def request_token(key: TossKey) -> str:
    """client_credentials 로 토큰을 받는다. 받은 토큰은 부른 쪽이 쓰고 버린다."""
    form: dict[str, str] = {
        "grant_type": "client_credentials",
        "client_id": key.client_id,
        "client_secret": key.client_secret,
    }
    response: httpx.Response = send("POST", "/oauth2/token", form=form)
    if response.status_code != 200:
        raise TossRefused(reason_for_token_failure(response))
    try:
        return TokenAnswer.model_validate_json(response.content).access_token
    except ValidationError:
        raise TossRefused("unreachable") from None


def get_accounts_once_more_if_limited(token: str) -> httpx.Response:
    """계좌 목록을 부른다. 429 면 기다려 한 번 더 부른다.

    목록을 보여 준 직후 저장하면 같은 초에 두 번 불러 한도에 걸린다.
    """
    headers: dict[str, str] = {"Authorization": f"Bearer {token}"}
    response: httpx.Response = send("GET", "/api/v1/accounts", headers=headers)
    if response.status_code != 429:
        return response
    time.sleep(RATE_LIMIT_WAIT_SECONDS)
    return send("GET", "/api/v1/accounts", headers=headers)


def fetch_accounts(token: str) -> list[TossAccount]:
    response: httpx.Response = get_accounts_once_more_if_limited(token)
    if response.status_code != 200:
        raise TossRefused(reason_for_accounts_failure(response))
    try:
        items: list[AccountItem] = AccountsAnswer.model_validate_json(response.content).result
    except ValidationError:
        raise TossRefused("unreachable") from None
    return [TossAccount(item.account_seq, item.account_no, item.account_type) for item in items]


def list_toss_accounts(key: TossKey) -> list[TossAccount]:
    """그 키로 토큰을 받아 계좌 목록을 가져온다. 계좌가 없으면 TossRefused("no_account")."""
    accounts: list[TossAccount] = fetch_accounts(request_token(key))
    if not accounts:
        raise TossRefused("no_account")
    return accounts


def find_public_ip() -> str | None:
    """바깥 서비스에 물어 이 PC 의 공인 IP 를 알아낸다. 닿지 못하거나 IP 가 아니면 None."""
    try:
        response: httpx.Response = httpx.get(
            get_settings().public_ip_url, timeout=REQUEST_TIMEOUT_SECONDS
        )
        return str(ip_address(response.text.strip())) if response.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None


def is_ip_allowed(key: TossKey) -> bool:
    """토큰 발급과 계좌 목록을 불러 토스가 이 PC 의 IP 를 받는지 본다.

    계좌가 없어도 호출은 받았으므로 허용이다. 키가 거부되면 TossKeyRejected,
    닿지 못하면 TossUnreachable.
    """
    try:
        list_toss_accounts(key)
    except TossRefused as error:
        if error.reason == "invalid_key":
            raise TossKeyRejected() from None
        if error.reason == "unreachable":
            raise TossUnreachable() from None
        return error.reason != "ip_not_allowed"
    return True


def check_ip_allowed(key: TossKey) -> IpCheckResult:
    """승인과 실행이 켜기 전에도 쓴다. 토스의 주문 API 는 부르지 않는다."""
    return IpCheckResult(allowed=is_ip_allowed(key), address=find_public_ip())
