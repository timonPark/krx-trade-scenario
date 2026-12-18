"""과거 자료 모으기가 쓰는 이어 받기 조회.

토스 일봉 한 쪽, 네이버 수급 한 쪽과 종목 목록, DART 요청 제한과 공시 시작일.
"""

from datetime import date

import pytest

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.broker.toss import TossCandlePage, fetch_daily_candle_page
from krx_trade_scenario.collect.dart import fetch_report
from krx_trade_scenario.collect.financials import Quarter
from krx_trade_scenario.collect.naver import Flow, ListedStock, fetch_flows, fetch_listed_stocks
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, read_disclosures
from krx_trade_scenario.outbound import ServiceRefused
from tests.fake_dart import CELLTRION_CORP_CODE, FakeDart
from tests.fake_naver import CELLTRION, FakeNaver, celltrion_flows
from tests.fake_toss import FAKE_CLIENT_ID, FAKE_CLIENT_SECRET, FakeToss, closed_fake_candles


def listed(code: str, name: str, end_type: str = "stock") -> dict[str, str]:
    return {"itemCode": code, "stockName": name, "stockEndType": end_type}


KEY: TossKey = TossKey(client_id=FAKE_CLIENT_ID, client_secret=FAKE_CLIENT_SECRET)


def test_candle_page_follows_next_before_to_older_candles(fake_toss: FakeToss) -> None:
    fake_toss.histories = {"068270": closed_fake_candles(250)}

    first: TossCandlePage = fetch_daily_candle_page(KEY, "068270")
    second: TossCandlePage = fetch_daily_candle_page(KEY, "068270", first.next_before)

    assert len(first.candles) == 200 and len(second.candles) == 50
    assert first.candles[0].day > second.candles[-1].day
    assert first.next_before is not None and first.next_before.startswith(
        second.candles[-1].day.isoformat()
    )
    assert second.next_before is None
    assert fake_toss.candle_queries[1]["before"] == first.next_before


def test_candle_page_is_oldest_first(fake_toss: FakeToss) -> None:
    fake_toss.histories = {"068270": closed_fake_candles(30)}

    days: list[date] = [c.day for c in fetch_daily_candle_page(KEY, "068270").candles]

    assert days == sorted(days)


def test_flows_before_a_bizdate_come_from_the_day_before(fake_naver: FakeNaver) -> None:
    fake_naver.stocks = {CELLTRION: celltrion_flows(130)}

    first: list[Flow] = fetch_flows(CELLTRION, page_size=60)
    second: list[Flow] = fetch_flows(CELLTRION, bizdate=first[0].day, page_size=60)

    assert len(first) == len(second) == 60
    assert second[-1].day < first[0].day
    assert "bizdate=" + first[0].day.strftime("%Y%m%d") in fake_naver.requests[-1].path


def test_listed_stocks_walk_every_page(fake_naver: FakeNaver) -> None:
    fake_naver.list_page_size = 2
    fake_naver.listed = {
        "KOSPI": [
            listed("005930", "삼성전자"),
            listed("005935", "삼성전자우"),
            listed("069500", "KODEX 200", "etf"),
        ],
        "KOSDAQ": [listed("196170", "알테오젠")],
    }

    stocks: list[ListedStock] = fetch_listed_stocks("KOSPI") + fetch_listed_stocks("KOSDAQ")

    assert [s.code for s in stocks] == ["005930", "005935", "069500", "196170"]
    assert stocks[2].end_type == "etf" and stocks[0].name == "삼성전자"


def test_dart_request_limit_is_its_own_reason(fake_dart: FakeDart) -> None:
    fake_dart.forced_status = "020"

    with pytest.raises(ServiceRefused) as refused:
        fetch_report(CELLTRION_CORP_CODE, Quarter(2026, 3), "CFS")

    assert (refused.value.service, refused.value.reason) == ("dart", "dart_limit")


def test_disclosures_since_a_given_day(fake_dart: FakeDart) -> None:
    records: list[DisclosureRecord] = read_disclosures(
        CELLTRION_CORP_CODE, date(2026, 12, 11), since=date(2021, 10, 1)
    )

    list_params: list[dict[str, str]] = [
        p for path, p in fake_dart.requests if path.endswith("list.json")
    ]
    assert {p["bgn_de"] for p in list_params} == {"20211001"}
    assert len(records) == 4
