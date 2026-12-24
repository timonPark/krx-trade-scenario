"""종목 자료의 토스 칸(이름, 현재가, 일봉·지표)과 네이버 칸(수급). 받지 못하면 빈 값과 Missing."""

from dataclasses import fields
from datetime import datetime

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.broker.toss import (
    TossCandle,
    TossPrice,
    fetch_daily_candles,
    fetch_price,
    fetch_stock_name,
)
from krx_trade_scenario.collect.indicators import Indicators, closed_candles, compute_indicators
from krx_trade_scenario.collect.missing import DAILY, FLOWS, NAME, PRICE, Missing
from krx_trade_scenario.collect.naver import Flow, fetch_flows
from krx_trade_scenario.outbound import ServiceRefused

NO_INDICATORS: Indicators = Indicators(**{field.name: None for field in fields(Indicators)})


def read_name(key: TossKey, stock_code: str) -> tuple[str | None, list[Missing]]:
    try:
        name: str | None = fetch_stock_name(key, stock_code)
    except ServiceRefused as error:
        return None, [Missing(NAME, error.reason)]
    return name, [] if name is not None else [Missing(NAME, "stock_not_found")]


def read_price(key: TossKey, stock_code: str) -> tuple[TossPrice | None, list[Missing]]:
    try:
        return fetch_price(key, stock_code), []
    except ServiceRefused as error:
        return None, [Missing(PRICE, error.reason)]


def read_daily(
    key: TossKey, stock_code: str, asked_at: datetime
) -> tuple[list[TossCandle], Indicators, list[Missing]]:
    """끝난 일봉과 지표. 진행 중인 오늘 봉은 부르기 전 시각(asked_at)으로 가려 뺀다.

    일봉을 받지 못하면 지표를 모두 비우고 이유는 일봉에만 적는다. 받았는데 끝난 일봉이 모자라면
    (새로 상장한 종목 등) 지표마다 too_few_candles 를 적는다.
    """
    try:
        candles: list[TossCandle] = fetch_daily_candles(key, stock_code)
    except ServiceRefused as error:
        return [], NO_INDICATORS, [Missing(DAILY, error.reason)]
    closed: list[TossCandle] = closed_candles(candles, asked_at)
    values, too_few = compute_indicators(closed)
    return closed, values, [Missing(name, "too_few_candles") for name in too_few]


def read_flows(stock_code: str) -> tuple[list[Flow], list[Missing]]:
    """최근 20거래일 외국인·기관 순매수, 오래된 날부터."""
    try:
        return fetch_flows(stock_code), []
    except ServiceRefused as error:
        return [], [Missing(FLOWS, error.reason)]
