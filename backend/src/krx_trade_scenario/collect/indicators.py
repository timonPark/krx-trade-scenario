"""일봉으로 계산하는 지표. 순수 함수다: 받은 일봉과 시각만 쓴다.

RSI 와 ATR 은 토스 앱과 같은 Wilder 평활이다 (docs/toss-api.md 9절).
일봉이 기간보다 적으면 None 이고, 0 으로 채우지 않는다. 일봉은 오래된 것부터 받는다.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone

from krx_trade_scenario.broker.toss import TossCandle

KST: timezone = timezone(timedelta(hours=9))
# 토스 일봉의 종가는 20:00 까지의 마지막 체결이다 (docs/toss-api.md 7절).
# 그 전의 오늘 봉은 진행 중이다.
DAY_ENDS_AT: time = time(20, 0)


@dataclass(frozen=True)
class Indicators:
    ma5: float | None
    ma20: float | None
    ma60: float | None
    ma120: float | None
    rsi14: float | None
    atr14: float | None
    avg_trading_value_20: float | None


def closed_candles(candles: Sequence[TossCandle], now: datetime) -> list[TossCandle]:
    """끝난 일봉만. 오늘(한국 시각) 봉은 20:00 이 되어야 끝난 것으로 본다."""
    local: datetime = now.astimezone(KST)
    if local.time() >= DAY_ENDS_AT:
        return list(candles)
    return [candle for candle in candles if candle.day < local.date()]


def moving_average(candles: Sequence[TossCandle], period: int) -> float | None:
    """마지막 period 개 종가의 단순 평균."""
    if len(candles) < period:
        return None
    return round(sum(candle.close for candle in candles[-period:]) / period, 2)


def wilder_average(values: Sequence[float], period: int) -> float:
    """Wilder 평활. 첫 평균은 처음 period 개의 단순 평균, 그 뒤는 앞 평균에 1/period 씩 섞는다."""
    average: float = sum(values[:period]) / period
    for value in values[period:]:
        average = (average * (period - 1) + value) / period
    return average


def wilder_rsi(candles: Sequence[TossCandle], period: int) -> float | None:
    changes: list[int] = [b.close - a.close for a, b in zip(candles, candles[1:], strict=False)]
    if len(changes) < period:
        return None
    gain: float = wilder_average([max(change, 0) for change in changes], period)
    loss: float = wilder_average([max(-change, 0) for change in changes], period)
    if gain == loss == 0:
        return 50.0  # 기간 내내 종가가 그대로면 과매수도 과매도도 아니다
    if loss == 0:
        return 100.0
    return round(100 - 100 / (1 + gain / loss), 2)


def true_range(previous: TossCandle, current: TossCandle) -> int:
    return max(
        current.high - current.low,
        abs(current.high - previous.close),
        abs(current.low - previous.close),
    )


def wilder_atr(candles: Sequence[TossCandle], period: int) -> float | None:
    ranges: list[int] = [true_range(a, b) for a, b in zip(candles, candles[1:], strict=False)]
    if len(ranges) < period:
        return None
    return round(wilder_average(ranges, period), 2)


def average_trading_value(candles: Sequence[TossCandle], period: int) -> float | None:
    """마지막 period 일의 평균 거래대금(원). 토스 일봉에 거래대금이 없어 종가 × 거래량으로 한다."""
    if len(candles) < period:
        return None
    return float(round(sum(c.close * c.volume for c in candles[-period:]) / period))


def compute_indicators(candles: Sequence[TossCandle]) -> tuple[Indicators, list[str]]:
    """지표와, 일봉이 모자라 계산하지 못한 지표의 이름."""
    values: Indicators = Indicators(
        ma5=moving_average(candles, 5),
        ma20=moving_average(candles, 20),
        ma60=moving_average(candles, 60),
        ma120=moving_average(candles, 120),
        rsi14=wilder_rsi(candles, 14),
        atr14=wilder_atr(candles, 14),
        avg_trading_value_20=average_trading_value(candles, 20),
    )
    too_few: list[str] = [name for name, value in vars(values).items() if value is None]
    return values, too_few
