"""종목 자료: 종목코드 하나로 모은 자료. 현재가, 일봉, 지표를 채우고 뒤의 이슈가 칸을 더한다.

로그인할 때 풀어 둔 토스 키로 부르므로 비밀번호를 묻지 않는다. 받지 못한 항목은 0 이나 빈 값으로
채우지 않고 missing 에 이유와 함께 적는다.
"""

from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path
from pydantic import BaseModel

from krx_trade_scenario.accounts.toss_key import TossKey, UnlockedToss
from krx_trade_scenario.api.auth import Refusal, require_session_toss
from krx_trade_scenario.broker.toss import (
    TossCandle,
    TossPrice,
    TossRefused,
    fetch_daily_candles,
    fetch_price,
)
from krx_trade_scenario.collect.indicators import closed_candles, compute_indicators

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


class MissingItem(BaseModel):
    """받지 못한 항목과 이유. 이유는 토스 실패의 이름이거나 too_few_candles(일봉이 모자람)다."""

    item: str
    reason: str


class StockData(BaseModel):
    stock_code: str
    price: StockPrice | None
    daily: list[DailyCandle]
    indicators: Indicators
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


def to_daily(candle: TossCandle) -> DailyCandle:
    return DailyCandle(**asdict(candle))


@router.get(
    "/{stock_code}/data",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        409: {"model": Refusal},
        422: {"model": Refusal},
    },
)
def read_stock_data(
    stock_code: StockCode, toss: Annotated[UnlockedToss, Depends(require_session_toss)]
) -> StockData:
    price, price_missing = read_price(toss.key, stock_code)
    candles, daily_missing = read_daily(toss.key, stock_code)
    indicators, indicator_missing = read_indicators(candles, daily_failed=bool(daily_missing))
    return StockData(
        stock_code=stock_code,
        price=price,
        daily=[to_daily(candle) for candle in candles],
        indicators=indicators,
        missing=price_missing + daily_missing + indicator_missing,
    )
