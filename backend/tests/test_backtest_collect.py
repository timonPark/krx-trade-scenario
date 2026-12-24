"""과거 자료 모으기 (#115) 를 가짜 토스·DART·네이버 서버로 돌린다.

오늘은 2026-12-11 10:00 이다. 판정 첫날은 2021-12-11, 일봉은 2021-02-14, 수급·공시는 2021-11-01 까지
거슬러 받아야 한다.
"""

from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.collect import (
    CollectAborted,
    Gaps,
    Period,
    Summary,
    collect_history,
    pace_services,
    period_for,
)
from krx_trade_scenario.backtest.store import Failure, FiledReport
from krx_trade_scenario.collect.financials import Quarter
from krx_trade_scenario.collect.indicators import KST
from tests.fake_dart import FakeDart
from tests.fake_naver import FakeNaver, flow_row, trading_days
from tests.fake_toss import (
    FAKE_CLIENT_ID,
    FAKE_CLIENT_SECRET,
    FakeToss,
    closed_fake_candles,
    toss_candle,
    trading_days_back,
)

KEY: TossKey = TossKey(client_id=FAKE_CLIENT_ID, client_secret=FAKE_CLIENT_SECRET)
NOW: datetime = datetime(2026, 12, 11, 10, 0, tzinfo=KST)
TINY: Gaps = Gaps(toss=0.0, dart=0.0, naver=0.0)
CELLTRION: str = "068270"
SAMSUNG: str = "005930"
QUIET: str = "900110"
GONE: str = "057050"
CANDLE_DAYS: int = 1600
FLOW_DAYS: int = 1400


def listed(code: str, name: str, end_type: str = "stock") -> dict[str, str]:
    return {"itemCode": code, "stockName": name, "stockEndType": end_type}


def quiet_candles() -> list[dict[str, str]]:
    """거래대금이 10억에 크게 못 미치는 종목 (종가 1,000원 × 10주)."""
    return [toss_candle(day, 1000, 10) for day in trading_days_back(date(2026, 12, 10), 300)]


def flow_history(code: str) -> list[dict[str, object]]:
    return [flow_row(day, i, -i, code) for i, day in enumerate(trading_days(FLOW_DAYS))]


@pytest.fixture
def market(fake_toss: FakeToss, fake_dart: FakeDart, fake_naver: FakeNaver) -> None:
    """셀트리온(DART 에 있음), 삼성전자(DART 에 없음), 거래가 적은 종목, 토스에 없는 종목.

    ETF 와 스팩은 목록에 있지만 대상이 아니다.
    """
    fake_naver.listed = {
        "KOSPI": [
            listed(SAMSUNG, "삼성전자"),
            listed("069500", "KODEX 200", "etf"),
            listed(GONE, "사라진종목"),
        ],
        "KOSDAQ": [
            listed(CELLTRION, "셀트리온"),
            listed("0068Y0", "비엔케이제3호스팩"),
            listed(QUIET, "조용한종목"),
        ],
    }
    fake_toss.histories = {
        CELLTRION: closed_fake_candles(CANDLE_DAYS),
        SAMSUNG: closed_fake_candles(CANDLE_DAYS),
        QUIET: quiet_candles(),
    }
    fake_naver.stocks = {CELLTRION: flow_history(CELLTRION), SAMSUNG: flow_history(SAMSUNG)}


def collect(root: Path) -> Summary:
    return collect_history(KEY, NOW, root, lambda line: None, TINY)


def test_period_reaches_back_far_enough_to_judge_the_first_day() -> None:
    period: Period = period_for(date(2026, 12, 11))

    assert period.first_day == date(2021, 12, 11)
    assert period.candles_from == date(2021, 2, 14)
    assert period.flows_from == date(2021, 11, 1)
    assert period.first_quarter == Quarter(2020, 1)
    early: Period = period_for(date(2028, 2, 29))
    assert early.first_day == date(2023, 2, 28)
    assert early.first_quarter == Quarter(2021, 2)  # 2022Q3 의 전년 같은 분기와 그 앞


@pytest.mark.usefixtures("market")
def test_each_chosen_stock_gets_its_files(tmp_path: Path) -> None:
    summary: Summary = collect(tmp_path)

    assert [s.code for s in store.read_stocks(tmp_path)] == [SAMSUNG, CELLTRION]
    assert summary.stocks == 2
    for kind in store.DATA_KINDS:
        assert store.has_data(tmp_path, CELLTRION, kind)
    assert store.has_data(tmp_path, SAMSUNG, "candles")
    assert store.has_data(tmp_path, SAMSUNG, "flows")
    assert not (tmp_path / QUIET).exists() and not (tmp_path / "069500").exists()


@pytest.mark.usefixtures("market")
def test_candles_follow_next_before_without_gaps_or_overlaps(
    tmp_path: Path, fake_toss: FakeToss
) -> None:
    collect(tmp_path)

    days: list[date] = [c.day for c in store.read_candles(tmp_path, CELLTRION)]
    source: list[date] = trading_days_back(date(2026, 12, 10), CANDLE_DAYS)
    assert days == source[source.index(days[0]) :]
    assert days[0] <= date(2021, 2, 14) < days[0] + timedelta(days=300)
    befores: list[str] = [
        q["before"] for q in fake_toss.candle_queries if q["symbol"] == CELLTRION and "before" in q
    ]
    assert len(befores) == len(set(befores))


@pytest.mark.usefixtures("market")
def test_flows_reach_back_and_do_not_repeat_days(tmp_path: Path) -> None:
    collect(tmp_path)

    days: list[date] = [f.day for f in store.read_flows(tmp_path, CELLTRION)]
    assert days == sorted(set(days))
    assert days[0] <= date(2021, 11, 1) and days[-1] == date(2026, 12, 10)  # 오늘 줄은 뺀다


@pytest.mark.usefixtures("market")
def test_every_quarter_has_its_filing_day(tmp_path: Path) -> None:
    collect(tmp_path)

    reports: list[FiledReport] = store.read_financials(tmp_path, CELLTRION)
    assert [r.quarter for r in reports] == ["2025Q2", "2025Q3", "2026Q1", "2026Q2", "2026Q3"]
    assert [r.filed_on for r in reports][-1] == date(2026, 11, 14)
    assert all(r.filed_on > date(2025, 6, 30) for r in reports)
    assert store.read_disclosures(tmp_path, CELLTRION)[0].title == "분기보고서 (2026.09)"


@pytest.mark.usefixtures("market")
def test_second_run_does_not_ask_again_for_what_it_has(
    tmp_path: Path, fake_toss: FakeToss, fake_dart: FakeDart, fake_naver: FakeNaver
) -> None:
    collect(tmp_path)
    fake_toss.candle_queries.clear()
    fake_dart.requests.clear()
    fake_naver.requests.clear()

    collect(tmp_path)

    assert {q["symbol"] for q in fake_toss.candle_queries} == {QUIET, GONE}
    assert fake_dart.requests == []
    assert all("/trend" not in r.path for r in fake_naver.requests)
    assert [s.code for s in store.read_stocks(tmp_path)] == [SAMSUNG, CELLTRION]


@pytest.mark.usefixtures("market")
def test_one_failing_stock_does_not_stop_the_rest(tmp_path: Path, fake_naver: FakeNaver) -> None:
    fake_naver.stocks[SAMSUNG] = [{"itemCode": SAMSUNG, "bizdate": "없음"}]

    summary: Summary = collect(tmp_path)

    assert set(store.read_failures(tmp_path)) == {
        Failure(GONE, "사라진종목", "candles", "stock_not_found"),
        Failure(SAMSUNG, "삼성전자", "financials", "not_in_dart"),
        Failure(SAMSUNG, "삼성전자", "disclosures", "not_in_dart"),
        Failure(SAMSUNG, "삼성전자", "flows", "naver_changed"),
    }
    assert summary.failures == 4
    assert store.has_data(tmp_path, CELLTRION, "flows")


@pytest.mark.usefixtures("market")
def test_a_preferred_stock_is_collected_from_the_common_stocks_company(
    tmp_path: Path, fake_naver: FakeNaver, fake_toss: FakeToss
) -> None:
    preferred: str = "06827K"
    fake_naver.listed["KOSPI"].append(listed(preferred, "셀트리온우"))
    fake_toss.histories[preferred] = closed_fake_candles(CANDLE_DAYS)

    collect(tmp_path)

    assert store.read_financials(tmp_path, preferred) == store.read_financials(tmp_path, CELLTRION)
    assert store.read_disclosures(tmp_path, preferred) == store.read_disclosures(
        tmp_path, CELLTRION
    )


@pytest.mark.usefixtures("market")
def test_dart_limit_stops_only_dart_and_the_next_run_continues(
    tmp_path: Path, fake_dart: FakeDart
) -> None:
    fake_dart.forced_status, fake_dart.forced_path = "020", "/api/fnlttSinglAcntAll.json"

    collect(tmp_path)

    limited: set[Failure] = {f for f in store.read_failures(tmp_path) if f.reason == "dart_limit"}
    assert {(f.code, f.item) for f in limited} >= {(CELLTRION, "financials")}
    assert store.has_data(tmp_path, CELLTRION, "flows")
    assert not store.has_data(tmp_path, CELLTRION, "financials")

    fake_dart.forced_status = None
    collect(tmp_path)

    assert store.has_data(tmp_path, CELLTRION, "financials")
    assert all(f.reason != "dart_limit" for f in store.read_failures(tmp_path))


@pytest.mark.usefixtures("market")
def test_a_refused_toss_key_stops_the_run(tmp_path: Path, fake_toss: FakeToss) -> None:
    fake_toss.refuse_key()

    with pytest.raises(CollectAborted, match="invalid_key"):
        collect(tmp_path)


def test_a_missing_stock_list_stops_the_run(tmp_path: Path, fake_naver: FakeNaver) -> None:
    fake_naver.status = 500

    with pytest.raises(CollectAborted, match="종목 목록"):
        collect(tmp_path)


def test_each_service_is_paced_within_its_limit(
    fake_toss: FakeToss, fake_dart: FakeDart, fake_naver: FakeNaver, monkeypatch: pytest.MonkeyPatch
) -> None:
    kept: dict[str, float] = {}
    monkeypatch.setattr(
        "krx_trade_scenario.backtest.collect.keep_gap",
        lambda url, seconds: kept.__setitem__(url, seconds),
    )

    pace_services(Gaps())

    assert kept[fake_toss.base_url] >= 1 / 15
    assert kept[fake_dart.base_url] >= 0.2
    assert kept[fake_naver.base_url] >= 0.3


@pytest.mark.usefixtures("market")
def test_todays_unfinished_candle_is_left_out(tmp_path: Path, fake_toss: FakeToss) -> None:
    today: dict[str, str] = toss_candle(NOW.date(), 999000, 99_000_000)
    fake_toss.histories = {**(fake_toss.histories or {}), QUIET: quiet_candles() + [today]}
    fake_toss.histories[CELLTRION] = closed_fake_candles(CANDLE_DAYS) + [today]

    collect(tmp_path)

    assert store.read_candles(tmp_path, CELLTRION)[-1].day == date(2026, 12, 10)
    assert QUIET not in {s.code for s in store.read_stocks(tmp_path)}


@pytest.mark.usefixtures("market")
def test_a_failure_midway_leaves_no_half_file(tmp_path: Path, fake_toss: FakeToss) -> None:
    fake_toss.history_fail_after = {CELLTRION: 3}

    collect(tmp_path)

    assert not store.has_data(tmp_path, CELLTRION, "candles")
    assert Failure(CELLTRION, "셀트리온", "candles", "unreachable") in store.read_failures(tmp_path)
    fake_toss.history_fail_after = {}
    collect(tmp_path)
    assert store.has_data(tmp_path, CELLTRION, "candles")


@pytest.mark.usefixtures("market")
def test_overlapping_candle_pages_keep_each_day_once(tmp_path: Path, fake_toss: FakeToss) -> None:
    fake_toss.overlapping_pages = True

    collect(tmp_path)

    days: list[date] = [c.day for c in store.read_candles(tmp_path, CELLTRION)]
    assert days == sorted(set(days)) and days[0] <= date(2021, 2, 14)


@pytest.mark.usefixtures("market")
def test_a_young_stock_keeps_the_flows_it_has(tmp_path: Path, fake_naver: FakeNaver) -> None:
    fake_naver.stocks[CELLTRION] = flow_history(CELLTRION)[:100]

    collect(tmp_path)

    assert len(store.read_flows(tmp_path, CELLTRION)) == 99  # 오늘 줄을 뺀 100 줄


@pytest.mark.usefixtures("market")
def test_a_repeated_flow_page_is_a_failure(tmp_path: Path, fake_naver: FakeNaver) -> None:
    fake_naver.ignores_bizdate = True

    collect(tmp_path)

    assert not store.has_data(tmp_path, CELLTRION, "flows")
    assert Failure(CELLTRION, "셀트리온", "flows", "naver_changed") in store.read_failures(tmp_path)


@pytest.mark.usefixtures("market")
def test_holder_limit_leaves_no_disclosures(tmp_path: Path, fake_dart: FakeDart) -> None:
    fake_dart.forced_status, fake_dart.forced_path = "020", "/api/majorstock.json"

    collect(tmp_path)

    assert not store.has_data(tmp_path, CELLTRION, "disclosures")
    failures: list[Failure] = store.read_failures(tmp_path)
    assert Failure(CELLTRION, "셀트리온", "disclosures", "dart_limit") in failures
    assert len({(f.code, f.item) for f in failures}) == len(failures)


@pytest.mark.usefixtures("market")
def test_a_quarter_only_in_separate_statements_is_kept(tmp_path: Path, fake_dart: FakeDart) -> None:
    fake_dart.reports[(Quarter(2025, 2), "OFS")] = fake_dart.reports.pop((Quarter(2025, 2), "CFS"))

    collect(tmp_path)

    assert store.read_financials(tmp_path, CELLTRION)[0].quarter == "2025Q2"


@pytest.mark.usefixtures("market")
def test_a_later_corrected_previous_report_delays_the_filing_day(
    tmp_path: Path, fake_dart: FakeDart
) -> None:
    fake_dart.receipts[Quarter(2026, 2)] = "20261201000009"  # 3분기 보고서(11-14) 뒤 정정

    collect(tmp_path)

    filed: dict[str, date] = {
        r.quarter: r.filed_on for r in store.read_financials(tmp_path, CELLTRION)
    }
    assert filed["2026Q3"] == date(2026, 12, 1)


@pytest.mark.usefixtures("market")
def test_the_first_day_stays_when_collection_resumes_later(tmp_path: Path) -> None:
    collect(tmp_path)

    later: datetime = NOW + timedelta(days=40)
    collect_history(KEY, later, tmp_path, lambda line: None, TINY)

    assert store.read_json(tmp_path / "period.json") == {"first_day": "2021-12-11"}


@pytest.mark.usefixtures("market")
def test_an_aborted_run_leaves_its_own_failures(tmp_path: Path, fake_toss: FakeToss) -> None:
    store.write_failures(tmp_path, [Failure("000000", "옛 실패", "flows", "naver_failed")])
    fake_toss.refuse_key()

    with pytest.raises(CollectAborted):
        collect(tmp_path)

    assert store.read_failures(tmp_path) == []


@pytest.mark.usefixtures("market")
def test_collect_paces_the_services(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    paced: list[Gaps] = []
    monkeypatch.setattr("krx_trade_scenario.backtest.collect.pace_services", paced.append)

    collect(tmp_path)

    assert paced == [TINY]


@pytest.mark.usefixtures("market")
def test_a_stock_listed_twice_is_collected_once(tmp_path: Path, fake_naver: FakeNaver) -> None:
    fake_naver.listed["KOSDAQ"].append(listed(CELLTRION, "셀트리온"))

    collect(tmp_path)

    assert [s.code for s in store.read_stocks(tmp_path)] == [SAMSUNG, CELLTRION]
