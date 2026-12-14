"""네이버 증권의 날짜별 외국인·기관 순매수 (docs/naver-api.md).

공식 API 가 아니라 모양이 바뀔 수 있어, 바뀐 것을 실패의 하나로 다룬다. 줄 하나라도 필드가 없거나
정수로 읽지 못하면 전체를 받지 못한 것으로 본다. 0 으로 채우지 않는다.

값은 한국거래소만의 수량(주)이다. 가장 최근 날 줄은 잠정치일 수 있으나 응답으로는 가를 수 없어
받은 그대로 둔다 (naver-api.md 5절).
"""

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

import httpx

from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import Unreachable, call

NaverFailure = Literal["naver_unreachable", "naver_failed", "naver_changed", "naver_no_data"]
FLOW_DAYS: int = 20
HEADERS: dict[str, str] = {"User-Agent": "Mozilla/5.0"}
# "+44,749", "-6,159", "0" 처럼 부호와 세 자리마다 쉼표가 붙은 정수.
QUANTITY_PATTERN: re.Pattern[str] = re.compile(r"[+-]?\d{1,3}(,\d{3})*")
BIZDATE_PATTERN: re.Pattern[str] = re.compile(r"\d{8}")


class NaverRefused(Exception):
    """수급을 받지 못했다. reason 으로 이유를 가린다."""

    def __init__(self, reason: NaverFailure) -> None:
        super().__init__(reason)
        self.reason: NaverFailure = reason


@dataclass(frozen=True)
class Flow:
    """하루의 순매수(주). 매수 우위면 양수."""

    day: date
    foreign_net: int
    institution_net: int


def parse_quantity(value: object) -> int:
    """ "+44,749", "-6,159", "0" 을 정수로. 그 모양이 아니면 ValueError."""
    if not isinstance(value, str) or not QUANTITY_PATTERN.fullmatch(value):
        raise ValueError(value)
    return int(value.replace(",", ""))


def parse_bizdate(value: object) -> date:
    """ "20261211" 을 날짜로. 8자리 숫자 문자열이 아니면 ValueError."""
    if not isinstance(value, str) or not BIZDATE_PATTERN.fullmatch(value):
        raise ValueError(value)
    return datetime.strptime(value, "%Y%m%d").date()


def parse_flow(row: object, stock_code: str) -> Flow:
    """응답의 한 줄. 필드가 없거나 읽지 못하거나 다른 종목의 줄이면 ValueError."""
    if not isinstance(row, dict) or row.get("itemCode") != stock_code:
        raise ValueError(row)
    try:
        return Flow(
            day=parse_bizdate(row["bizdate"]),
            foreign_net=parse_quantity(row["foreignerPureBuyQuant"]),
            institution_net=parse_quantity(row["organPureBuyQuant"]),
        )
    except KeyError as error:
        raise ValueError(error) from None


def request_flows(stock_code: str) -> httpx.Response:
    url: str = f"{get_settings().naver_base_url}/api/stock/{stock_code}/trend?pageSize={FLOW_DAYS}"
    try:
        response: httpx.Response = call("GET", url, headers=HEADERS)
    except Unreachable:
        raise NaverRefused("naver_unreachable") from None
    if response.status_code != 200:
        raise NaverRefused("naver_failed")
    return response


def fetch_flows(stock_code: str) -> list[Flow]:
    """최근 20거래일, 오래된 날부터. 빈 배열은 없는 종목이거나 경로가 바뀐 것이다.

    20줄보다 적어도 받는다 (새로 상장한 종목). 날 사이가 비었는지, 최근 날이 오래됐는지는 값을 쓰는
    M3 규칙 판정이 본다 (docs/naver-api.md).
    """
    try:
        body: object = request_flows(stock_code).json()
        if not isinstance(body, list):
            raise ValueError(body)
        flows: list[Flow] = [parse_flow(row, stock_code) for row in body]
        if len({flow.day for flow in flows}) != len(flows):
            raise ValueError("same day twice")
    except ValueError:
        raise NaverRefused("naver_changed") from None
    if not flows:
        raise NaverRefused("naver_no_data")
    return sorted(flows, key=lambda flow: flow.day)
