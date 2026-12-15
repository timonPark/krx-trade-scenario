"""사도 되는 종목 판정: 기본 안 2.1 의 1~5번 (#106)."""

from dataclasses import replace
from datetime import date, timedelta

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, Period, QuarterReport
from krx_trade_scenario.strategy.conditions import JudgingData
from krx_trade_scenario.strategy.eligibility import Eligibility, judge_eligibility
from tests.test_strategy_conditions import BASE, TODAY, candle, candles_with_closes, report

# 150일 동안 날마다 100원씩 오른 종가: 어제 종가 > 60일 평균 > 120일 평균, 60일 평균도 오른다.
RISING: list[TossCandle] = candles_with_closes([150_000 + 100 * i for i in range(150)])
CASH_KEYS: tuple[str, ...] = ("revenue", "receivables", "operating_cash_flow", "operating_income")


def quarter(period: Period, *values: int) -> QuarterReport:
    """매출, 매출채권, 영업현금흐름, 영업이익 차례."""
    return report(period, dict(zip(CASH_KEYS, values, strict=True)))


GOOD_REPORTS: list[QuarterReport] = [
    quarter("latest", 1000, 100, 90, 120),
    quarter("year_ago", 1000, 100, 80, 100),
]


def buying_flows() -> list[Flow]:
    return [Flow(c.day, 1_000, 1_000) for c in RISING[-20:]]


GOOD: JudgingData = replace(BASE, candles=RISING, reports=GOOD_REPORTS, flows=buying_flows())


def outcome(result: Eligibility, name: str) -> str:
    return next(c.outcome for c in result.criteria if c.name == name)


def test_a_stock_passing_all_five_is_eligible() -> None:
    result: Eligibility = judge_eligibility(GOOD)
    assert [(c.name, c.outcome) for c in result.criteria] == [
        ("trend", "pass"),
        ("earnings", "pass"),
        ("cash_conversion", "pass"),
        ("foreign_selling", "pass"),
        ("new_shares", "pass"),
    ]
    assert result.eligible


def test_trend_needs_rising_averages() -> None:
    flat: list[TossCandle] = candles_with_closes([150_000] * 150)
    falling: list[TossCandle] = candles_with_closes([170_000 - 100 * i for i in range(150)])
    assert outcome(judge_eligibility(replace(GOOD, candles=flat)), "trend") == "fail"
    assert outcome(judge_eligibility(replace(GOOD, candles=falling)), "trend") == "fail"


def test_trend_needs_120_finished_candles() -> None:
    short: JudgingData = replace(GOOD, candles=RISING[-119:])
    result: Eligibility = judge_eligibility(short)
    assert outcome(result, "trend") == "unknown"
    assert not result.eligible
    assert outcome(judge_eligibility(replace(GOOD, candles=RISING[-120:])), "trend") == "pass"
    with_today: list[TossCandle] = RISING[-119:] + [candle(TODAY, 999_999)]
    assert outcome(judge_eligibility(replace(GOOD, candles=with_today)), "trend") == "unknown"


def test_trend_fails_when_any_one_comparison_fails() -> None:
    """오름세에서 하나씩만 깬다: 어제 급락(종가 ≤ 60일 평균), 60일 평균이 120일 평균 아래,
    최근 20일만 내려 60일 평균이 20거래일 전보다 낮음."""
    yesterday_drop: list[TossCandle] = RISING[:-1] + [candle(RISING[-1].day, 150_000)]
    old_high: list[TossCandle] = candles_with_closes(
        [200_000] * 60 + [150_000 + 100 * i for i in range(90)]
    )
    # 60일 평균(203,333) < 20거래일 전 60일 평균(266,667).
    # 종가 > 60일 평균 > 120일 평균(185,000) 은 맞다.
    late_dip: list[TossCandle] = candles_with_closes(
        [100_000] * 40 + [300_000] * 20 + [200_000] * 40 + [210_000] * 20
    )
    for days in (yesterday_drop, old_high, late_dip):
        result: Eligibility = judge_eligibility(replace(GOOD, candles=days))
        assert outcome(result, "trend") == "fail"
        assert not result.eligible


def test_earnings_zero_fails_and_same_as_a_year_ago_passes() -> None:
    zero: list[QuarterReport] = [report("latest", {"operating_income": 0}), GOOD_REPORTS[1]]
    same: list[QuarterReport] = [report("latest", {"operating_income": 100}), GOOD_REPORTS[1]]
    assert outcome(judge_eligibility(replace(GOOD, reports=zero)), "earnings") == "fail"
    assert outcome(judge_eligibility(replace(GOOD, reports=same)), "earnings") == "pass"
    smaller: list[QuarterReport] = [report("latest", {"operating_income": 99}), GOOD_REPORTS[1]]
    result: Eligibility = judge_eligibility(replace(GOOD, reports=smaller))
    assert outcome(result, "earnings") == "fail"
    assert not result.eligible
    no_year_ago: Eligibility = judge_eligibility(replace(GOOD, reports=[GOOD_REPORTS[0]]))
    assert outcome(no_year_ago, "earnings") == "unknown"


def test_cash_conversion_worse_fails() -> None:
    worse: QuarterReport = quarter("latest", 1000, 150, 50, 120)
    result: Eligibility = judge_eligibility(replace(GOOD, reports=[worse, GOOD_REPORTS[1]]))
    assert outcome(result, "cash_conversion") == "fail"


def test_three_days_of_foreign_selling_fails() -> None:
    selling: list[Flow] = [Flow(c.day, -1, 0) for c in RISING[-3:]]
    assert outcome(judge_eligibility(replace(GOOD, flows=selling)), "foreign_selling") == "fail"


def notice(day: date, title: str) -> DisclosureRecord:
    return DisclosureRecord(date=day, title=title, kind="주요사항보고", largest_holder_change=False)


def test_new_shares_within_twenty_trading_days_fail() -> None:
    first: date = RISING[-20].day
    inside: DisclosureRecord = notice(first, "주요사항보고서(유상증자결정)")
    outside: DisclosureRecord = notice(first - timedelta(days=1), "주요사항보고서(유상증자결정)")
    bonds: DisclosureRecord = notice(TODAY, "주요사항보고서(전환사채권발행결정)")
    warrants: DisclosureRecord = notice(TODAY, "주요사항보고서(신주인수권부사채권발행결정)")
    for found, expected in (
        (inside, "fail"),
        (outside, "pass"),
        (bonds, "fail"),
        (warrants, "fail"),
    ):
        result: Eligibility = judge_eligibility(replace(GOOD, disclosures=[found]))
        assert outcome(result, "new_shares") == expected


def test_missing_financials_or_flows_are_unknown_and_not_eligible() -> None:
    no_dart: JudgingData = replace(GOOD, reports=[], missing=[Missing("financials", "no_dart_key")])
    no_flows: JudgingData = replace(GOOD, flows=[], missing=[Missing("flows", "naver_unreachable")])
    no_list: JudgingData = replace(GOOD, missing=[Missing("disclosures", "dart_unreachable")])
    assert outcome(judge_eligibility(no_dart), "earnings") == "unknown"
    assert outcome(judge_eligibility(no_dart), "cash_conversion") == "unknown"
    assert outcome(judge_eligibility(no_flows), "foreign_selling") == "unknown"
    assert outcome(judge_eligibility(no_list), "new_shares") == "unknown"
    assert not any(judge_eligibility(d).eligible for d in (no_dart, no_flows, no_list))


def test_unknown_carries_the_reason() -> None:
    no_flows: JudgingData = replace(GOOD, flows=[], missing=[Missing("flows", "naver_unreachable")])
    reasons: dict[str, str | None] = {
        c.name: c.reason for c in judge_eligibility(no_flows).criteria
    }
    assert reasons["foreign_selling"] == "flows:naver_unreachable"


def test_other_new_share_cases() -> None:
    """유무상증자는 유상증자를 포함한다. 오늘 뒤 접수일과 관계없는 공시는 보지 않는다."""
    both: DisclosureRecord = notice(TODAY, "주요사항보고서(유무상증자결정)")
    later: DisclosureRecord = notice(TODAY + timedelta(days=1), "주요사항보고서(유상증자결정)")
    other: DisclosureRecord = notice(TODAY, "주요사항보고서(자기주식취득결정)")
    expected: list[tuple[DisclosureRecord, str]] = [
        (both, "fail"),
        (later, "pass"),
        (other, "pass"),
    ]
    for found, result in expected:
        assert (
            outcome(judge_eligibility(replace(GOOD, disclosures=[found])), "new_shares") == result
        )
    few: JudgingData = replace(GOOD, candles=RISING[-19:])
    assert outcome(judge_eligibility(few), "new_shares") == "unknown"


def test_each_failing_criterion_makes_the_stock_ineligible() -> None:
    selling: list[Flow] = [Flow(c.day, -1, 0) for c in RISING[-3:]]
    worse: QuarterReport = quarter("latest", 1000, 150, 50, 120)
    bonds: DisclosureRecord = notice(TODAY, "주요사항보고서(전환사채권발행결정)")
    for changed in (
        replace(GOOD, flows=selling),
        replace(GOOD, reports=[worse, GOOD_REPORTS[1]]),
        replace(GOOD, disclosures=[bonds]),
    ):
        assert not judge_eligibility(changed).eligible


def test_missing_daily_candles_are_unknown_even_with_old_candles() -> None:
    stale: JudgingData = replace(GOOD, missing=[Missing("daily", "unreachable")])
    result: Eligibility = judge_eligibility(stale)
    assert outcome(result, "trend") == "unknown"
    assert outcome(result, "new_shares") == "unknown"


def test_unknown_reasons_for_financials_and_disclosures() -> None:
    no_dart: JudgingData = replace(GOOD, reports=[], missing=[Missing("financials", "no_dart_key")])
    no_list: JudgingData = replace(GOOD, missing=[Missing("disclosures", "dart_unreachable")])
    dart_reasons: dict[str, str | None] = {
        c.name: c.reason for c in judge_eligibility(no_dart).criteria
    }
    assert dart_reasons["earnings"] == "financials:no_dart_key"
    assert dart_reasons["cash_conversion"] == "financials:no_dart_key"
    list_reasons: dict[str, str | None] = {
        c.name: c.reason for c in judge_eligibility(no_list).criteria
    }
    assert list_reasons["new_shares"] == "disclosures:dart_unreachable"
