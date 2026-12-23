"""토스증권 Open API 클라이언트: 토큰 발급, 계좌 목록, IP 허용 확인, 현재가, 일봉, 매수 가능 금액
(docs/toss-api.md).

주문 API 는 이 모듈에 없다. 요청은 outbound.call 로 보내 토스 키와 토큰이 로그·오류 메시지에
나오지 않게 한다. 가리지 않은 계좌번호는 repr 에도 보이지 않는다.
"""

import threading
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from ipaddress import ip_address
from typing import Literal
from urllib.parse import urlencode

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import ServiceRefused, Unreachable, call

VISIBLE_DIGITS: int = 4
# 계좌 목록의 호출 한도는 초당 1회다 (docs/toss-api.md 3장). 넘으면 이만큼 기다려 한 번 더 부른다.
RATE_LIMIT_WAIT_SECONDS: float = 1.0
FailureReason = Literal[
    "invalid_key", "ip_not_allowed", "no_account", "stock_not_found", "unreachable"
]
# 일봉은 한 번에 200개까지 받는다 (docs/toss-api.md 9절).
DAILY_CANDLE_COUNT: int = 200
# 이 오류면 토큰을 새로 받아 한 번 다시 부른다 (docs/toss-api.md 2절).
STALE_TOKEN_CODES: frozenset[str] = frozenset({"expired-token", "token-revoked"})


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


class PriceItem(BaseModel):
    """현재가 하나. lastPrice 는 문자열로 온다 (docs/toss-api.md 8절)."""

    last_price: int = Field(alias="lastPrice")
    timestamp: datetime


class PricesAnswer(BaseModel):
    result: list[PriceItem]


class StockItem(BaseModel):
    """종목 정보 하나에서 쓰는 것 (docs/toss-api.md 11절)."""

    model_config = ConfigDict(frozen=True)

    name: str


class StocksAnswer(BaseModel):
    model_config = ConfigDict(frozen=True)

    result: list[StockItem]


@dataclass(frozen=True)
class TossPrice:
    price: int
    at: datetime


class CandleItem(BaseModel):
    """일봉 하나. 가격과 거래량은 문자열로 온다 (docs/toss-api.md 9절)."""

    timestamp: datetime
    open_price: int = Field(alias="openPrice")
    high_price: int = Field(alias="highPrice")
    low_price: int = Field(alias="lowPrice")
    close_price: int = Field(alias="closePrice")
    volume: int


class CandlePage(BaseModel):
    candles: list[CandleItem]
    next_before: str | None = Field(default=None, alias="nextBefore")


class CandlesAnswer(BaseModel):
    result: CandlePage


class BuyingPowerResult(BaseModel):
    """매수 가능 금액. 현금 기준, 원 단위, 문자열로 온다 (docs/toss-api.md 10절)."""

    cash_buying_power: int = Field(alias="cashBuyingPower")


class BuyingPowerAnswer(BaseModel):
    result: BuyingPowerResult


@dataclass(frozen=True)
class TossCandlePage:
    """일봉 한 쪽 (오래된 것부터)과, 더 옛날을 이어 받을 때 before 로 넘길 값 (없으면 None)."""

    candles: list["TossCandle"]
    next_before: str | None


@dataclass(frozen=True)
class TossCandle:
    """일봉 하나. 한국거래소와 넥스트레이드를 합친 값이다 (docs/toss-api.md 7절)."""

    day: date
    open: int
    high: int
    low: int
    close: int
    volume: int


# client_id 마다 지금 쓰는 토큰. 토스는 클라이언트당 토큰 하나만 받으므로 함께 쓴다.
_tokens: dict[str, str] = {}
_token_lock: threading.Lock = threading.Lock()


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


def reason_for_read_failure(response: httpx.Response) -> FailureReason:
    """조회 API 의 실패 이유. 모르는 실패는 닿지 못한 것으로 본다."""
    code: str = read_error_code(response)
    if response.status_code == 403 and code == "ip-not-allowed":
        return "ip_not_allowed"
    if response.status_code == 404 and code == "stock-not-found":
        return "stock_not_found"
    return "unreachable"


def send(
    method: str,
    path: str,
    form: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """토스에 요청 하나를 보낸다. 닿지 못하면 ServiceRefused("toss", "unreachable")."""
    url: str = f"{get_settings().toss_base_url}{path}"
    try:
        return call(method, url, form=form, headers=headers)
    except Unreachable:
        raise ServiceRefused("toss", "unreachable") from None


def request_token(key: TossKey) -> str:
    """client_credentials 로 토큰을 받는다. 받은 토큰은 부른 쪽이 쓰고 버린다."""
    form: dict[str, str] = {
        "grant_type": "client_credentials",
        "client_id": key.client_id,
        "client_secret": key.client_secret,
    }
    response: httpx.Response = send("POST", "/oauth2/token", form=form)
    if response.status_code != 200:
        raise ServiceRefused("toss", reason_for_token_failure(response))
    try:
        return TokenAnswer.model_validate_json(response.content).access_token
    except ValidationError:
        raise ServiceRefused("toss", "unreachable") from None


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
        raise ServiceRefused("toss", reason_for_read_failure(response))
    try:
        items: list[AccountItem] = AccountsAnswer.model_validate_json(response.content).result
    except ValidationError:
        raise ServiceRefused("toss", "unreachable") from None
    return [TossAccount(item.account_seq, item.account_no, item.account_type) for item in items]


def list_toss_accounts(key: TossKey) -> list[TossAccount]:
    """그 키로 토큰을 받아 계좌 목록을 가져온다. 계좌가 없으면 ServiceRefused(no_account)."""
    accounts: list[TossAccount] = fetch_accounts(request_token(key))
    if not accounts:
        raise ServiceRefused("toss", "no_account")
    return accounts


def find_public_ip() -> str | None:
    """바깥 서비스에 물어 이 PC 의 공인 IP 를 알아낸다. 닿지 못하거나 IP 가 아니면 None."""
    try:
        response: httpx.Response = call("GET", get_settings().public_ip_url)
        return str(ip_address(response.text.strip())) if response.status_code == 200 else None
    except (Unreachable, ValueError):
        return None


def is_ip_allowed(key: TossKey) -> bool:
    """토큰 발급과 계좌 목록을 불러 토스가 이 PC 의 IP 를 받는지 본다.

    계좌가 없어도 호출은 받았으므로 허용이다. 키가 거부되거나 닿지 못하면 ServiceRefused
    (`invalid_key`, `unreachable`)를 그대로 올려 보낸다.
    """
    try:
        list_toss_accounts(key)
    except ServiceRefused as error:
        if error.reason in ("invalid_key", "unreachable"):
            raise
        return error.reason != "ip_not_allowed"
    return True


def check_ip_allowed(key: TossKey) -> IpCheckResult:
    """승인과 실행이 켜기 전에도 쓴다. 토스의 주문 API 는 부르지 않는다.

    키가 거부되면 ServiceRefused(invalid_key), 닿지 못하면 ServiceRefused(unreachable).
    """
    return IpCheckResult(allowed=is_ip_allowed(key), address=find_public_ip())


def forget_toss_tokens() -> None:
    """메모리의 토큰을 모두 버린다. 테스트가 쓴다."""
    with _token_lock:
        _tokens.clear()


def shared_token(key: TossKey, stale: str | None = None) -> str:
    """그 키의 토큰. 없거나 stale 과 같으면 새로 받는다. 동시에 받아 서로 끊지 않게 잠근다."""
    with _token_lock:
        if _tokens.get(key.client_id) in (None, stale):
            _tokens[key.client_id] = request_token(key)
        return _tokens[key.client_id]


def bearer_headers(token: str, extra: dict[str, str] | None = None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", **(extra or {})}


def is_stale_token(response: httpx.Response) -> bool:
    return response.status_code == 401 and read_error_code(response) in STALE_TOKEN_CODES


def get_with_shared_token(
    key: TossKey, path: str, extra: dict[str, str] | None = None
) -> httpx.Response:
    """함께 쓰는 토큰으로 조회한다. 만료되었거나 끊긴 토큰이면 새로 받아 한 번만 다시 부른다.

    extra 는 토큰 말고 더 실을 헤더다 (계좌 헤더 등).
    """
    token: str = shared_token(key)
    response: httpx.Response = send("GET", path, headers=bearer_headers(token, extra))
    if not is_stale_token(response):
        return response
    return send("GET", path, headers=bearer_headers(shared_token(key, stale=token), extra))


def fetch_price(key: TossKey, stock_code: str) -> TossPrice:
    """종목의 현재가. 주문 API 는 부르지 않는다.

    받지 못하면 ServiceRefused (이유는 FailureReason).
    """
    response: httpx.Response = get_with_shared_token(key, f"/api/v1/prices?symbols={stock_code}")
    if response.status_code != 200:
        raise ServiceRefused("toss", reason_for_read_failure(response))
    try:
        item: PriceItem = PricesAnswer.model_validate_json(response.content).result[0]
    except (ValidationError, IndexError):
        raise ServiceRefused("toss", "unreachable") from None
    return TossPrice(price=item.last_price, at=item.timestamp)


def fetch_stock_name(key: TossKey, stock_code: str) -> str | None:
    """종목 이름. 토스는 없는 종목에 200 과 빈 배열을 주므로 그때는 None. 실패는 ServiceRefused."""
    response: httpx.Response = get_with_shared_token(key, f"/api/v1/stocks?symbols={stock_code}")
    if response.status_code != 200:
        raise ServiceRefused("toss", reason_for_read_failure(response))
    try:
        found: list[StockItem] = StocksAnswer.model_validate_json(response.content).result
    except ValidationError:
        raise ServiceRefused("toss", "unreachable") from None
    return found[0].name if found else None


def to_candle(item: CandleItem) -> TossCandle:
    return TossCandle(
        item.timestamp.date(),
        item.open_price,
        item.high_price,
        item.low_price,
        item.close_price,
        item.volume,
    )


def candles_path(stock_code: str, before: str | None) -> str:
    query: dict[str, str] = {
        "symbol": stock_code,
        "interval": "1d",
        "count": str(DAILY_CANDLE_COUNT),
    }
    return f"/api/v1/candles?{urlencode(query | ({'before': before} if before else {}))}"


def fetch_daily_candle_page(
    key: TossKey, stock_code: str, before: str | None = None
) -> TossCandlePage:
    """일봉 200개를 오래된 것부터. before 를 주면 그 날을 포함해 그 앞을 받는다.

    before 가 없으면 진행 중인 오늘 봉이 들어 있을 수 있다. 받지 못하면 ServiceRefused.
    주문 API 는 부르지 않는다.
    """
    response: httpx.Response = get_with_shared_token(key, candles_path(stock_code, before))
    if response.status_code != 200:
        raise ServiceRefused("toss", reason_for_read_failure(response))
    try:
        page: CandlePage = CandlesAnswer.model_validate_json(response.content).result
    except ValidationError:
        raise ServiceRefused("toss", "unreachable") from None
    candles: list[TossCandle] = sorted((to_candle(i) for i in page.candles), key=lambda c: c.day)
    return TossCandlePage(candles, page.next_before)


def fetch_daily_candles(key: TossKey, stock_code: str) -> list[TossCandle]:
    """최근 일봉 200개를 오래된 것부터. 진행 중인 오늘 봉이 들어 있을 수 있다."""
    return fetch_daily_candle_page(key, stock_code).candles


def fetch_buying_power(key: TossKey, account_seq: int) -> int:
    """그 계좌의 현금 매수 가능 금액(원). 받지 못하면 ServiceRefused. 주문 API 는 부르지 않는다."""
    account: dict[str, str] = {"X-Tossinvest-Account": str(account_seq)}
    response: httpx.Response = get_with_shared_token(
        key, "/api/v1/buying-power?currency=KRW", account
    )
    if response.status_code != 200:
        raise ServiceRefused("toss", reason_for_read_failure(response))
    try:
        return BuyingPowerAnswer.model_validate_json(response.content).result.cash_buying_power
    except ValidationError:
        raise ServiceRefused("toss", "unreachable") from None
