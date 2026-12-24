"""collect 의 종목 자료 함수를 HTTP 경로 없이 부른다 (가짜 토스·DART·네이버 서버)."""

from datetime import UTC, date, datetime

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.stock import read_daily, read_flows, read_name, read_price
from krx_trade_scenario.collect.stock_dart import read_dart
from tests.fake_dart import FakeDart
from tests.fake_naver import FakeNaver
from tests.fake_toss import FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FakeToss

KEY: TossKey = TossKey(client_id=FAKE_CLIENT_ID, client_secret=FAKE_CLIENT_SECRET)
TODAY: date = date(2026, 12, 11)
# 장 중 (한국 시각 10:00). 그날 봉은 진행 중이라 빠진다.
DURING_MARKET: datetime = datetime(2026, 12, 11, 1, 0, tzinfo=UTC)
# 그날 거래가 끝난 뒤 (한국 시각 20:30). 그날 봉이 들어간다.
AFTER_CLOSE: datetime = datetime(2026, 12, 11, 11, 30, tzinfo=UTC)


def test_read_price_gives_the_price(fake_toss: FakeToss) -> None:
    price, missing = read_price(KEY, "068270")

    assert price is not None and price.price == 100000
    assert missing == []


def test_read_price_without_toss_gives_the_reason() -> None:
    assert read_price(KEY, "068270") == (None, [Missing("price", "unreachable")])


def test_read_daily_leaves_out_the_unfinished_candle_by_the_asked_time(fake_toss: FakeToss) -> None:
    fake_toss.with_today_candle = True

    candles, indicators, missing = read_daily(KEY, "068270", DURING_MARKET)

    assert len(candles) == 199
    assert candles[-1].day < TODAY
    assert indicators.ma5 is not None
    assert missing == []


def test_read_daily_keeps_the_finished_candle_after_the_close(fake_toss: FakeToss) -> None:
    fake_toss.with_today_candle = True

    candles, _, _ = read_daily(KEY, "068270", AFTER_CLOSE)

    assert len(candles) == 200
    assert candles[-1].day == TODAY


def test_read_daily_with_too_few_candles_names_each_empty_indicator(fake_toss: FakeToss) -> None:
    fake_toss.candle_count = 100

    _, indicators, missing = read_daily(KEY, "068270", DURING_MARKET)

    assert indicators.ma120 is None
    assert missing == [Missing("ma120", "too_few_candles")]


def test_read_daily_without_toss_empties_indicators_with_the_daily_reason() -> None:
    candles, indicators, missing = read_daily(KEY, "068270", DURING_MARKET)

    assert candles == []
    assert all(value is None for value in vars(indicators).values())
    assert missing == [Missing("daily", "unreachable")]


def test_read_flows_gives_flows(fake_naver: FakeNaver) -> None:
    flows, missing = read_flows("068270")

    assert len(flows) == 20
    assert missing == []


def test_read_flows_without_naver_gives_the_reason() -> None:
    assert read_flows("068270") == ([], [Missing("flows", "naver_unreachable")])


def test_read_name_gives_the_toss_name_of_a_preferred_stock(fake_toss: FakeToss) -> None:
    fake_toss.stock_names = {"005935": "삼성전자우"}

    assert read_name(KEY, "005935") == ("삼성전자우", [])


def test_read_name_of_an_unknown_stock_gives_the_reason(fake_toss: FakeToss) -> None:
    assert read_name(KEY, "999999") == (None, [Missing("name", "stock_not_found")])


def test_read_name_refused_by_toss_gives_the_reason(fake_toss: FakeToss) -> None:
    fake_toss.stocks_failure = (500, "internal-error")

    assert read_name(KEY, "068270") == (None, [Missing("name", "unreachable")])


def test_read_dart_gives_three_quarters_and_disclosures(fake_dart: FakeDart) -> None:
    financials, disclosures, missing = read_dart("068270", TODAY)

    assert [(f.quarter, f.period) for f in financials] == [
        ("2026Q3", "latest"),
        ("2026Q2", "previous"),
        ("2025Q3", "year_ago"),
    ]
    assert len(disclosures) == 4
    assert missing == []


def test_read_dart_without_a_dart_key_gives_the_reasons() -> None:
    reason: str = "no_dart_key"
    expected: list[Missing] = [Missing("financials", reason), Missing("disclosures", reason)]
    assert read_dart("068270", TODAY) == ([], [], expected)
