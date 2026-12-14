"""종목 자료: 종목코드 하나로 모은 자료. 이름·재무·공시(DART), 현재가·일봉·지표(토스), 수급(네이버).

화면이 칸마다 따로 불러 받는 대로 그리도록 출처마다 경로가 하나다. 토스 칸은 로그인할 때 풀어 둔
토스 키로 부르므로 비밀번호를 묻지 않고, DART·네이버 칸은 로그인만 있으면 된다. 받지 못한 항목은
0 이나 빈 값으로 채우지 않고 missing 에 이유와 함께 적는다.
"""

from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel

from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.toss_key import TossKey, UnlockedToss
from krx_trade_scenario.api.auth import Refusal, require_account, require_session_toss
from krx_trade_scenario.api.stock_dart import (
    Disclosure,
    QuarterFinancials,
    read_dart_data,
    read_stock_name,
)
from krx_trade_scenario.broker.toss import (
    TossCandle,
    TossPrice,
    TossRefused,
    fetch_daily_candles,
    fetch_price,
)
from krx_trade_scenario.collect.indicators import KST, closed_candles, compute_indicators
from krx_trade_scenario.collect.naver import Flow, NaverRefused, fetch_flows

router: APIRouter = APIRouter(prefix="/api/stocks")
StockCode = Annotated[str, Path(pattern=r"^[0-9]{6}$")]


class StockPrice(BaseModel):
    """현재가(원)와 토스가 그 값을 낸 시각."""

    price: int
    at: datetime


class DailyCandle(BaseModel):
    """끝난 일봉 하나 (한국거래소와 넥스트레이드를 합친 값). 거래대금은 토스가 주지 않는다."""

    day: date
    open: int
    high: int
    low: int
    close: int
    volume: int


class Indicators(BaseModel):
    """끝난 일봉으로 계산한 지표. 계산할 수 없으면 null. RSI·ATR 은 Wilder 방식."""

    ma5: float | None
    ma20: float | None
    ma60: float | None
    ma120: float | None
    rsi14: float | None
    atr14: float | None
    avg_trading_value_20: float | None


class DailyFlow(BaseModel):
    """하루의 외국인·기관 순매수. 한국거래소만의 수량(주)이고, 매수 우위면 양수다."""

    date: date
    foreign_net: int
    institution_net: int


class MissingItem(BaseModel):
    """받지 못한 항목과 이유. 이유는 토스 실패의 이름, too_few_candles(일봉이 모자람),
    DART 의 이유(api/stock_dart.py), 또는 네이버의 이유(collect/naver.py)다."""

    item: str
    reason: str


class StockName(BaseModel):
    """종목 이름 (DART 회사 목록의 회사 이름)."""

    name: str | None
    missing: list[MissingItem]


class StockPriceData(BaseModel):
    price: StockPrice | None
    missing: list[MissingItem]


class StockDailyData(BaseModel):
    daily: list[DailyCandle]
    indicators: Indicators
    missing: list[MissingItem]


class StockFlowData(BaseModel):
    # 최근 20거래일, 오래된 날부터. 가장 최근 날은 잠정치일 수 있다 (docs/naver-api.md 5절).
    flows: list[DailyFlow]
    missing: list[MissingItem]


class StockDartData(BaseModel):
    # 최근, 직전, 전년 같은 분기 차례. 보고서가 없는 분기는 빠지고 missing 에 있다.
    financials: list[QuarterFinancials]
    # 최근 90일 공시, 최근 것부터.
    disclosures: list[Disclosure]
    missing: list[MissingItem]


NO_INDICATORS: Indicators = Indicators(
    ma5=None, ma20=None, ma60=None, ma120=None, rsi14=None, atr14=None, avg_trading_value_20=None
)


def read_price(key: TossKey, stock_code: str) -> tuple[StockPrice | None, list[MissingItem]]:
    try:
        quoted: TossPrice = fetch_price(key, stock_code)
    except TossRefused as error:
        return None, [MissingItem(item="price", reason=error.reason)]
    return StockPrice(price=quoted.price, at=quoted.at), []


def read_daily(key: TossKey, stock_code: str) -> tuple[list[TossCandle], list[MissingItem]]:
    """끝난 일봉. 진행 중인 오늘 봉은 부르기 전 시각으로 가려 뺀다. 못 받으면 빈 목록과 이유."""
    asked_at: datetime = datetime.now(UTC)
    try:
        candles: list[TossCandle] = fetch_daily_candles(key, stock_code)
    except TossRefused as error:
        return [], [MissingItem(item="daily", reason=error.reason)]
    return closed_candles(candles, asked_at), []


def read_indicators(
    candles: list[TossCandle], daily_failed: bool
) -> tuple[Indicators, list[MissingItem]]:
    """일봉을 받지 못했으면 지표를 모두 비우고, 그 이유는 일봉 쪽에 이미 있다.

    받았는데 끝난 일봉이 모자라면(새로 상장한 종목 등) 지표마다 too_few_candles 를 적는다.
    """
    if daily_failed:
        return NO_INDICATORS, []
    values, too_few = compute_indicators(candles)
    missing: list[MissingItem] = [MissingItem(item=n, reason="too_few_candles") for n in too_few]
    return Indicators(**asdict(values)), missing


def read_flows(stock_code: str) -> tuple[list[DailyFlow], list[MissingItem]]:
    try:
        flows: list[Flow] = fetch_flows(stock_code)
    except NaverRefused as error:
        return [], [MissingItem(item="flows", reason=error.reason)]
    return [
        DailyFlow(date=f.day, foreign_net=f.foreign_net, institution_net=f.institution_net)
        for f in flows
    ], []


def to_missing(pairs: list[tuple[str, str]]) -> list[MissingItem]:
    return [MissingItem(item=item, reason=reason) for item, reason in pairs]


def to_daily(candle: TossCandle) -> DailyCandle:
    return DailyCandle(**asdict(candle))


LOGIN_REFUSALS: dict[int | str, dict[str, object]] = {
    401: {"model": Refusal},
    403: {"model": Refusal},
    422: {"model": Refusal},
}
TOSS_REFUSALS: dict[int | str, dict[str, object]] = {**LOGIN_REFUSALS, 409: {"model": Refusal}}
LoggedIn = Annotated[Account, Depends(require_account)]
SessionToss = Annotated[UnlockedToss, Depends(require_session_toss)]


def today_in_korea() -> date:
    return datetime.now(KST).date()


@router.get("/{stock_code}/name", responses=LOGIN_REFUSALS)
def read_name(stock_code: StockCode, account: LoggedIn) -> StockName:
    name, missing = read_stock_name(stock_code, today_in_korea())
    return StockName(name=name, missing=to_missing(missing))


@router.get("/{stock_code}/price", responses=TOSS_REFUSALS)
def read_stock_price(stock_code: StockCode, toss: SessionToss) -> StockPriceData:
    price, missing = read_price(toss.key, stock_code)
    return StockPriceData(price=price, missing=missing)


@router.get("/{stock_code}/daily", responses=TOSS_REFUSALS)
def read_stock_daily(stock_code: StockCode, toss: SessionToss) -> StockDailyData:
    candles, daily_missing = read_daily(toss.key, stock_code)
    indicators, indicator_missing = read_indicators(candles, daily_failed=bool(daily_missing))
    return StockDailyData(
        daily=[to_daily(candle) for candle in candles],
        indicators=indicators,
        missing=daily_missing + indicator_missing,
    )


@router.get("/{stock_code}/flows", responses=LOGIN_REFUSALS)
def read_stock_flows(stock_code: StockCode, account: LoggedIn) -> StockFlowData:
    flows, missing = read_flows(stock_code)
    return StockFlowData(flows=flows, missing=missing)


@router.get("/{stock_code}/dart", responses=LOGIN_REFUSALS)
def read_stock_dart(stock_code: StockCode, account: LoggedIn) -> StockDartData:
    financials, disclosures, missing = read_dart_data(stock_code, today_in_korea())
    return StockDartData(
        financials=financials, disclosures=disclosures, missing=to_missing(missing)
    )
