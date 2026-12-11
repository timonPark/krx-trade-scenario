"""지표 함수. 기대값은 손으로 계산했다 (기간 3 의 작은 일봉 묶음)."""

from datetime import date, datetime, timedelta, timezone

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.indicators import (
    average_trading_value,
    closed_candles,
    compute_indicators,
    moving_average,
    wilder_atr,
    wilder_rsi,
)

KST: timezone = timezone(timedelta(hours=9))


def candle(day: int, high: int, low: int, close: int, volume: int = 100) -> TossCandle:
    return TossCandle(date(2026, 12, day), close, high, low, close, volume)


# (고가, 저가, 종가): 참값 범위는 2, 3, 3, 4. 종가 변화는 +1, +2, -1, +2.
SMALL: list[TossCandle] = [
    candle(1, 11, 9, 10, volume=100),
    candle(2, 12, 10, 11, volume=200),
    candle(3, 14, 11, 13, volume=300),
    candle(4, 13, 10, 12, volume=400),
    candle(5, 16, 12, 14, volume=500),
]


def test_moving_average_is_the_plain_mean_of_the_last_closes() -> None:
    assert moving_average(SMALL, 3) == 13.0  # (13 + 12 + 14) / 3
    assert moving_average(SMALL, 5) == 12.0


def test_rsi_uses_wilder_smoothing() -> None:
    # 종가 10, 11, 12, 11, 13, 12 → 변화 +1 +1 -1 +2 -1.
    closes: list[TossCandle] = [
        candle(day, close + 1, close - 1, close)
        for day, close in enumerate([10, 11, 12, 11, 13, 12], 1)
    ]
    # 첫 평균 이득 2/3, 손실 1/3 → (+2) 이득 10/9, 손실 2/9 → (-1) 이득 20/27, 손실 13/27.
    # RS = 20/13, RSI = 100 - 100 / (1 + 20/13) = 60.606...
    assert wilder_rsi(closes, 3) == 60.61


def test_rsi_is_100_when_there_is_no_loss() -> None:
    assert wilder_rsi(SMALL[:3], 2) == 100.0


def test_atr_uses_wilder_smoothing_of_true_range() -> None:
    # 참값 범위 2, 3, 3, 4. 첫 평균 8/3, 다음 (8/3 × 2 + 4) / 3 = 28/9 = 3.111...
    assert wilder_atr(SMALL, 3) == 3.11


def test_average_trading_value_is_close_times_volume() -> None:
    # 12 × 400 = 4,800, 14 × 500 = 7,000 → 평균 5,900 원.
    assert average_trading_value(SMALL, 2) == 5900.0


def test_too_few_candles_give_none() -> None:
    assert moving_average(SMALL, 6) is None
    assert wilder_rsi(SMALL, 5) is None  # 변화가 4개뿐
    assert wilder_atr(SMALL, 5) is None
    assert average_trading_value(SMALL, 6) is None


def test_compute_indicators_names_what_could_not_be_computed() -> None:
    values, too_few = compute_indicators(SMALL)

    assert values.ma5 == 12.0
    assert values.ma20 is None
    assert too_few == ["ma20", "ma60", "ma120", "rsi14", "atr14", "avg_trading_value_20"]


def test_todays_candle_is_left_out_until_20_oclock() -> None:
    today: TossCandle = candle(11, 20, 10, 15)
    candles: list[TossCandle] = [*SMALL, today]

    assert closed_candles(candles, datetime(2026, 12, 11, 15, 0, tzinfo=KST)) == SMALL
    assert closed_candles(candles, datetime(2026, 12, 11, 20, 0, tzinfo=KST)) == candles
    assert closed_candles(candles, datetime(2026, 12, 12, 9, 0, tzinfo=KST)) == candles


def test_true_range_uses_the_previous_close_on_gaps() -> None:
    gaps: list[TossCandle] = [
        candle(1, 11, 9, 10),
        candle(2, 15, 13, 14),  # 갭 상승: |15 − 10| = 5
        candle(3, 10, 8, 9),  # 갭 하락: |8 − 14| = 6
        candle(4, 11, 9, 10),  # 고저폭 2
    ]
    # 첫 평균 (5 + 6) / 2 = 5.5, 다음 (5.5 + 2) / 2 = 3.75
    assert wilder_atr(gaps, 2) == 3.75


def test_rsi_is_0_when_prices_only_fall_and_50_when_they_never_move() -> None:
    falling: list[TossCandle] = [candle(d, 20, 5, 15 - d) for d in range(1, 5)]
    flat: list[TossCandle] = [candle(d, 11, 9, 10) for d in range(1, 5)]

    assert wilder_rsi(falling, 3) == 0.0
    assert wilder_rsi(flat, 3) == 50.0


def rising(count: int) -> list[TossCandle]:
    return [
        TossCandle(date(2026, 1, 1) + timedelta(days=i), 100 + i, 110 + i, 90 + i, 100 + i, 10)
        for i in range(count)
    ]


def test_compute_indicators_uses_the_documented_periods() -> None:
    fourteen, _ = compute_indicators(rising(14))
    fifteen, _ = compute_indicators(rising(15))
    nineteen, _ = compute_indicators(rising(19))
    twenty, _ = compute_indicators(rising(20))

    assert (fourteen.rsi14, fourteen.atr14) == (None, None)
    assert (fifteen.rsi14, fifteen.atr14) == (100.0, 20.0)
    assert (nineteen.avg_trading_value_20, nineteen.ma20) == (None, None)
    assert twenty.avg_trading_value_20 == float(round(sum((100 + i) * 10 for i in range(20)) / 20))
    assert twenty.ma5 == 117.0
