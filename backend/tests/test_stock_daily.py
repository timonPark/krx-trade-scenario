"""종목 자료의 일봉과 지표 (가짜 토스 서버)."""

from collections.abc import Callable

import time_machine
from fastapi.testclient import TestClient
from httpx import Response

from tests.conftest import toss_missing
from tests.fake_toss import TODAY, TOSS_READ_PATHS, FakeToss, fake_close

INDICATOR_NAMES: list[str] = [
    "ma5", "ma20", "ma60", "ma120", "rsi14", "atr14", "avg_trading_value_20"
]  # fmt: skip


def read_stock(client: TestClient) -> dict[str, object]:
    response: Response = client.get("/api/stocks/068270/data")
    assert response.status_code == 200
    return response.json()


def test_daily_candles_and_indicators_come_with_the_price(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    data: dict[str, object] = read_stock(toss_connected())

    daily: list[dict[str, object]] = data["daily"]  # type: ignore[assignment]
    assert len(daily) == 200
    assert daily[-1] == {
        "day": "2026-12-10",
        "open": fake_close(199) - 200,
        "high": fake_close(199) + 1000,
        "low": fake_close(199) - 1000,
        "close": fake_close(199),
        "volume": 10199,
    }
    indicators: dict[str, object] = data["indicators"]  # type: ignore[assignment]
    assert all(indicators[name] is not None for name in INDICATOR_NAMES)
    assert indicators["ma5"] == round(sum(fake_close(i) for i in range(195, 200)) / 5, 2)
    assert toss_missing(data) == []
    assert data["price"] is not None


def test_todays_unfinished_candle_is_left_out(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.with_today_candle = True
    with time_machine.travel("2026-12-11 10:00 +0900"):
        data: dict[str, object] = read_stock(client)

    daily: list[dict[str, object]] = data["daily"]  # type: ignore[assignment]
    assert len(daily) == 199
    assert all(candle["day"] != TODAY.isoformat() for candle in daily)
    indicators: dict[str, object] = data["indicators"]  # type: ignore[assignment]
    assert indicators["ma5"] == round(sum(fake_close(i) for i in range(194, 199)) / 5, 2)


def test_100_candles_leave_only_ma120_empty_with_its_reason(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_count = 100

    data: dict[str, object] = read_stock(client)

    indicators: dict[str, object] = data["indicators"]  # type: ignore[assignment]
    assert indicators["ma120"] is None
    assert all(indicators[name] is not None for name in INDICATOR_NAMES if name != "ma120")
    assert toss_missing(data) == [{"item": "ma120", "reason": "too_few_candles"}]


def test_failed_candles_leave_daily_and_indicators_empty_but_keep_the_price(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.candle_failure = (500, "internal-error")

    data: dict[str, object] = read_stock(client)

    assert data["daily"] == []
    assert data["indicators"] == dict.fromkeys(INDICATOR_NAMES)
    assert toss_missing(data) == [{"item": "daily", "reason": "unreachable"}]
    assert data["price"] is not None


def test_only_read_paths_are_called(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    read_stock(toss_connected())

    assert "/api/v1/candles" in fake_toss.paths
    assert set(fake_toss.paths) <= TOSS_READ_PATHS


def test_candles_are_asked_as_200_daily_candles(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    read_stock(toss_connected())

    assert fake_toss.queries["/api/v1/candles"] == "symbol=068270&interval=1d&count=200"


def test_no_finished_candle_yet_lists_every_indicator_as_too_few(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.with_today_candle = True
    fake_toss.candle_count = 1
    with time_machine.travel("2026-12-11 10:00 +0900"):
        data: dict[str, object] = read_stock(client)

    assert data["daily"] == []
    assert toss_missing(data) == [
        {"item": name, "reason": "too_few_candles"} for name in INDICATOR_NAMES
    ]


def test_unreadable_candles_are_listed_as_missing(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    client: TestClient = toss_connected()
    fake_toss.candles_broken = True

    data: dict[str, object] = read_stock(client)

    assert data["daily"] == []
    assert toss_missing(data) == [{"item": "daily", "reason": "unreachable"}]
