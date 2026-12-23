"""네이버 증권의 날짜별 외국인·기관 순매수 (docs/naver-api.md).

공식 API 가 아니라 모양이 바뀔 수 있어, 바뀐 것을 실패의 하나로 다룬다. 줄 하나라도 필드가 없거나
정수로 읽지 못하면 전체를 받지 못한 것으로 본다. 0 으로 채우지 않는다.

값은 한국거래소만의 수량(주)이다. 가장 최근 날 줄은 잠정치일 수 있으나 응답으로는 가를 수 없어
받은 그대로 둔다 (naver-api.md 5절).
"""

import re
from collections.abc import Callable, Hashable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal
from urllib.parse import urlencode

import httpx

from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import ServiceRefused, Unreachable, call

NaverFailure = Literal["naver_unreachable", "naver_failed", "naver_changed", "naver_no_data"]
FLOW_DAYS: int = 20
# 시가총액 목록 한 쪽의 최대 항목 수 (docs/naver-api.md 8절).
LIST_PAGE_SIZE: int = 100
# 빠진 항목을 채우려고 목록을 다시 받는 횟수. 실제로 한 번에 1~3개가 빠졌다 (naver-api.md 10절).
MAX_LIST_READS: int = 5
HEADERS: dict[str, str] = {"User-Agent": "Mozilla/5.0"}
# "+44,749", "-6,159", "0" 처럼 부호와 세 자리마다 쉼표가 붙은 정수.
QUANTITY_PATTERN: re.Pattern[str] = re.compile(r"[+-]?\d{1,3}(,\d{3})*")
BIZDATE_PATTERN: re.Pattern[str] = re.compile(r"\d{8}")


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


@dataclass(frozen=True)
class ListedStock:
    """시가총액 목록의 한 종목. end_type 은 stock, etf, etn."""

    code: str
    name: str
    end_type: str


def request_naver(path: str, params: dict[str, str]) -> httpx.Response:
    """GET 하나. 닿지 못하거나 200 이 아니면 ServiceRefused."""
    url: str = f"{get_settings().naver_base_url}{path}?{urlencode(params)}"
    try:
        response: httpx.Response = call("GET", url, headers=HEADERS)
    except Unreachable:
        raise ServiceRefused("naver", "naver_unreachable") from None
    if response.status_code != 200:
        raise ServiceRefused("naver", "naver_failed")
    return response


def request_flows(stock_code: str, bizdate: date | None, page_size: int) -> httpx.Response:
    params: dict[str, str] = {"pageSize": str(page_size)}
    if bizdate is not None:
        params["bizdate"] = bizdate.strftime("%Y%m%d")
    return request_naver(f"/api/stock/{stock_code}/trend", params)


def fetch_flows(
    stock_code: str, bizdate: date | None = None, page_size: int = FLOW_DAYS
) -> list[Flow]:
    """최근 page_size 거래일(60까지), 오래된 날부터. bizdate 를 주면 그날 앞의 날부터 받는다.

    빈 배열은 없는 종목이거나 경로가 바뀐 것이다 (bizdate 가 상장 전이어도 비어 있다). 적게 와도
    받는다 (새로 상장한 종목). 날 사이가 비었는지, 최근 날이 오래됐는지는 값을 쓰는 M3 규칙 판정이
    본다 (docs/naver-api.md).
    """
    try:
        body: object = request_flows(stock_code, bizdate, page_size).json()
        if not isinstance(body, list):
            raise ValueError(body)
        flows: list[Flow] = [parse_flow(row, stock_code) for row in body]
        if len({flow.day for flow in flows}) != len(flows):
            raise ValueError("same day twice")
    except ValueError:
        raise ServiceRefused("naver", "naver_changed") from None
    if not flows:
        raise ServiceRefused("naver", "naver_no_data")
    return sorted(flows, key=lambda flow: flow.day)


def parse_listed(item: object) -> ListedStock:
    if not isinstance(item, dict):
        raise ValueError(item)
    values: list[object] = [item.get(k) for k in ("itemCode", "stockName", "stockEndType")]
    if not all(isinstance(value, str) and value for value in values):
        raise ValueError(item)
    return ListedStock(*(str(value) for value in values))


def fetch_page(path: str, key: str, page: int) -> tuple[list[object], int]:
    """목록 한 쪽의 항목과 전체 수. 모양이 다르면 ServiceRefused("naver", "naver_changed")."""
    params: dict[str, str] = {"page": str(page), "pageSize": str(LIST_PAGE_SIZE)}
    try:
        body: object = request_naver(path, params).json()
        if not isinstance(body, dict) or not isinstance(body.get(key), list):
            raise ValueError(body)
        return body[key], int(body["totalCount"])
    except (ValueError, KeyError, TypeError):
        raise ServiceRefused("naver", "naver_changed") from None


def fetch_all_pages[T](path: str, key: str, parse: Callable[[object], T]) -> list[T]:
    """목록의 끝까지. 끝을 넘긴 쪽은 404 가 오기도 하므로 전체 수를 채우면 멈춘다."""
    found: list[T] = []
    page: int = 1
    while True:
        items, total = fetch_page(path, key, page)
        try:
            found += [parse(item) for item in items]
        except ValueError:
            raise ServiceRefused("naver", "naver_changed") from None
        if not items or len(found) >= total:
            return found
        page += 1


def fetch_without_gaps[T: Hashable](path: str, key: str, parse: Callable[[object], T]) -> list[T]:
    """목록을 빠짐없이. 쪽을 넘기는 사이 순서가 바뀌면 겹친 만큼 빠지므로, 다시 받아 채운다."""
    found: dict[T, None] = {}
    for _ in range(MAX_LIST_READS):
        items: list[T] = fetch_all_pages(path, key, parse)
        found |= dict.fromkeys(items)
        if len(found) >= len(items):
            return list(found)
    raise ServiceRefused("naver", "naver_changed")


def fetch_listed_stocks(market: str) -> list[ListedStock]:
    """시장(KOSPI, KOSDAQ)의 시가총액 목록 전부. ETF·ETN 도 들어 있다 (docs/naver-api.md 8절)."""
    return fetch_all_pages(f"/api/stocks/marketValue/{market}", "stocks", parse_listed)


@dataclass(frozen=True)
class Theme:
    """네이버 증권의 테마 하나."""

    number: int
    name: str


def parse_theme(item: object) -> Theme:
    if not isinstance(item, dict):
        raise ValueError(item)
    number: object = item.get("no")
    name: object = item.get("name")
    if not isinstance(number, int) or not isinstance(name, str) or not name:
        raise ValueError(item)
    return Theme(number, name)


def fetch_themes() -> list[Theme]:
    """테마 전부. 하나도 없으면 모양이 바뀐 것이다 (docs/naver-api.md 10절)."""
    themes: list[Theme] = fetch_without_gaps("/api/stocks/theme", "groups", parse_theme)
    if not themes:
        raise ServiceRefused("naver", "naver_changed")
    return themes


def fetch_theme_stocks(number: int) -> list[ListedStock]:
    return fetch_without_gaps(f"/api/stocks/theme/{number}", "stocks", parse_listed)
