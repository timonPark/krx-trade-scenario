"""조건 하나의 판정 (#102). 경계 값에서 충족·불충족·확인 못 함."""

import ast
from dataclasses import fields, replace
from datetime import date, timedelta
from pathlib import Path

import pytest

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount, Quarter, QuarterFigures
from krx_trade_scenario.collect.indicators import wilder_rsi
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import (
    DisclosureRecord,
    Period,
    QuarterReport,
    quarter_reports,
)
from krx_trade_scenario.strategy.conditions import MarketData, Progress, Verdict, judge_condition
from krx_trade_scenario.strategy.model import (
    CashConversionWorse,
    Close,
    CloseStreak,
    Condition,
    DaysSinceApproval,
    DaysSinceRule,
    Disclosure,
    Financial,
    FinancialVsYearAgo,
    Indicator,
    NetSellStreak,
    Price,
    PriceRange,
    StopPrice,
    Volume,
)

TODAY: date = date(2026, 12, 15)
APPROVED_ON: date = date(2026, 12, 1)
MET: Verdict = Verdict("met")
UNMET: Verdict = Verdict("unmet")
STRATEGY_DIR: Path = Path(__file__).parents[1] / "src" / "krx_trade_scenario" / "strategy"


def candle(day: date, close: int, volume: int = 500_000) -> TossCandle:
    return TossCandle(day=day, open=close, high=close, low=close, close=close, volume=volume)


def candles_with_closes(closes: list[int]) -> list[TossCandle]:
    """오늘 앞의 끝난 일봉. 마지막 것이 어제다."""
    first: date = TODAY - timedelta(days=len(closes))
    return [candle(first + timedelta(days=i), close) for i, close in enumerate(closes)]


def report(period: Period, values: dict[str, int], margin: float | None = None) -> QuarterReport:
    amounts: dict[str, Amount] = {name: Amount(v, v) for name, v in values.items()}
    return QuarterReport("2026Q3", period, amounts, (margin, margin))


BASE: MarketData = MarketData(
    timings=frozenset({"intraday"}),
    today=TODAY,
    price=206_000,
    close=206_000,
    volume=500_000,
    candles=candles_with_closes([206_000] * 30),
    reports=[],
    disclosures=[],
    flows=[],
    missing=[],
)
PROGRESS: Progress = Progress(
    executed={},
    bought=0,
    holding=0,
    added=0,
    stop_price=201_500,
    approved_on=APPROVED_ON,
    days_since_approval=10,
)
PROGRESS_FIELDS: frozenset[str] = frozenset(f.name for f in fields(Progress))


def judge(condition: Condition, **changes: object) -> Verdict:
    """changes 가운데 진행 상태의 칸은 PROGRESS 에, 나머지는 종목 자료 BASE 에 넣는다."""
    progress: Progress = replace(
        PROGRESS, **{k: v for k, v in changes.items() if k in PROGRESS_FIELDS}
    )
    market: MarketData = replace(
        BASE, **{k: v for k, v in changes.items() if k not in PROGRESS_FIELDS}
    )
    return judge_condition(condition, market, [condition], progress)


def test_price_range_includes_both_ends() -> None:
    inside: PriceRange = PriceRange(low=205_000, high=208_000)
    assert [judge(inside, price=p) for p in (205_000, 208_000)] == [MET, MET]
    assert [judge(inside, price=p) for p in (204_999, 208_001)] == [UNMET, UNMET]


def test_close_below_the_current_stop_price() -> None:
    below_stop: Close = Close(op="lt", target=StopPrice())
    assert judge(below_stop, close=201_499) == MET
    assert judge(below_stop, close=201_500) == UNMET
    assert judge(below_stop, close=204_999, stop_price=205_000) == MET


def test_price_below_the_stop_price_minus_an_amount() -> None:
    emergency: Price = Price(op="lte", target=StopPrice(minus=3_000))
    assert judge(emergency, price=199_000, stop_price=202_000) == MET
    assert judge(emergency, price=199_001, stop_price=202_000) == UNMET


def test_close_streak_at_or_above() -> None:
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    above: list[TossCandle] = candles_with_closes([200_000, 216_000, 216_000])
    one_short: list[TossCandle] = candles_with_closes([200_000, 215_999, 216_000])
    assert judge(streak, close=216_000, candles=above) == MET
    assert judge(streak, close=216_000, candles=one_short) == UNMET
    assert judge(streak, close=215_999, candles=above) == UNMET


def test_close_streak_strictly_above() -> None:
    streak: CloseStreak = CloseStreak(op="gt", price=216_000, days=3)
    above: list[TossCandle] = candles_with_closes([200_000, 216_500, 216_500])
    touching: list[TossCandle] = candles_with_closes([200_000, 216_000, 216_500])
    assert judge(streak, close=216_500, candles=above) == MET
    assert judge(streak, close=216_500, candles=touching) == UNMET


def breakout_candles(gain: int, loss: int, days_after: int) -> list[TossCandle]:
    """돌파일 RSI14 가 정확히 100 × gain ÷ (gain + loss) 가 되는 일봉.

    돌파일까지 14번의 종가 변화가 한 번 내림(loss)과 한 번 오름(gain)뿐이라 Wilder 평활 없이
    첫 평균이 곧 RSI 다. 돌파일 뒤로 216,500원 마감이 days_after 일 이어진다.
    """
    start: int = 216_000 - gain + loss
    closes: list[int] = [start] + [start - loss] * 13 + [216_000] + [216_500] * days_after
    return candles_with_closes(closes)


def judge_breakout_rsi(days: list[TossCandle], streak_days: int = 3) -> Verdict:
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=streak_days)
    rsi: Indicator = Indicator(name="rsi14", op="gt", value=76.7, on="streak_start")
    return judge_condition(rsi, replace(BASE, close=216_500, candles=days), [streak, rsi])


def test_breakout_rsi_above_76_7() -> None:
    """예시 3번 증액: 216,000원 위 3거래일 안착 + 돌파일 RSI 76.7 초과."""
    assert wilder_rsi(breakout_candles(767, 233, 1)[:-1], 14) == 76.7
    assert judge_breakout_rsi(breakout_candles(768, 232, 1)) == MET
    assert judge_breakout_rsi(breakout_candles(767, 233, 1)) == UNMET


def test_breakout_day_stays_when_the_streak_runs_longer() -> None:
    """연속이 5일째여도 돌파일은 연속의 첫날이다. 3일 전 날로 밀리지 않는다."""
    long_run: list[TossCandle] = breakout_candles(767, 233, 3)
    assert judge_breakout_rsi(long_run) == UNMET
    assert wilder_rsi(long_run[:-2], 14) != 76.7


def test_breakout_rsi_needs_a_finished_breakout_day() -> None:
    today_only: list[TossCandle] = candles_with_closes([215_000] * 20)
    assert judge_breakout_rsi(today_only) == Verdict("unknown", "breakout_today")
    no_streak: Indicator = Indicator(name="rsi14", op="gt", value=76.7, on="streak_start")
    verdict: Verdict = judge_condition(no_streak, BASE, [no_streak])
    assert verdict == Verdict("unknown", "needs_one_streak_condition")


def test_indicator_today_uses_finished_candles() -> None:
    above_ma5: Indicator = Indicator(name="ma5", op="gte", value=206_000)
    assert judge(above_ma5) == MET
    assert judge(Indicator(name="ma5", op="gt", value=206_000)) == UNMET
    assert judge(above_ma5, candles=candles_with_closes([206_000] * 4)).outcome == "unknown"


def test_volume_at_least() -> None:
    enough: Volume = Volume(shares=1_000_000)
    assert judge(enough, volume=1_000_000) == MET
    assert judge(enough, volume=999_999) == UNMET


def test_trd_states_the_volume_until_1519() -> None:
    trd: str = (Path(__file__).parents[2] / "docs" / "TRD.md").read_text()
    assert "15:19 까지의 오늘 봉 거래량" in trd


def test_operating_margin_uses_the_standalone_quarter() -> None:
    below_30: Financial = Financial(item="operating_margin", op="lt", value=30.0)
    standalone_low: QuarterReport = report("latest", {}, margin=29.99)
    split: QuarterReport = QuarterReport("2026Q3", "latest", {}, (30.0, 29.99))
    assert judge(below_30, reports=[standalone_low]) == MET
    assert judge(below_30, reports=[report("latest", {}, margin=30.0)]) == UNMET
    assert judge(below_30, reports=[split]) == UNMET


def test_financial_against_the_same_quarter_a_year_ago() -> None:
    grew: FinancialVsYearAgo = FinancialVsYearAgo(item="operating_income", op="gte")
    year_ago: QuarterReport = report("year_ago", {"operating_income": 100})
    assert judge(grew, reports=[report("latest", {"operating_income": 100}), year_ago]) == MET
    assert judge(grew, reports=[report("latest", {"operating_income": 99}), year_ago]) == UNMET


def cash_reports(latest: dict[str, int], year_ago: dict[str, int]) -> list[QuarterReport]:
    return [report("latest", latest), report("year_ago", year_ago)]


def test_cash_conversion_worse_needs_both_signs() -> None:
    worse: CashConversionWorse = CashConversionWorse()
    base: dict[str, int] = {
        "revenue": 1000,
        "receivables": 100,
        "operating_cash_flow": 80,
        "operating_income": 100,
    }
    both: dict[str, int] = {**base, "receivables": 150, "operating_cash_flow": 50}
    only_receivables: dict[str, int] = {**base, "receivables": 150}
    assert judge(worse, reports=cash_reports(both, base)) == MET
    assert judge(worse, reports=cash_reports(only_receivables, base)) == UNMET
    loss_year_ago: dict[str, int] = {**base, "operating_income": 0}
    assert judge(worse, reports=cash_reports(both, loss_year_ago)) == UNMET
    no_sales: dict[str, int] = {**both, "revenue": 0}
    assert judge(worse, reports=cash_reports(no_sales, base)).outcome == "unknown"


def disclosure(day: date, title: str, kind: str, holder: bool = False) -> DisclosureRecord:
    return DisclosureRecord(date=day, title=title, kind=kind, largest_holder_change=holder)


def test_disclosures_after_approval() -> None:
    holder: Disclosure = Disclosure(type="largest_holder_change")
    correction: Disclosure = Disclosure(type="periodic_correction")
    before: DisclosureRecord = disclosure(
        APPROVED_ON - timedelta(days=1), "대량보유", "지분공시", True
    )
    after: DisclosureRecord = disclosure(
        APPROVED_ON + timedelta(days=1), "대량보유", "지분공시", True
    )
    fixed: DisclosureRecord = disclosure(TODAY, "[기재정정]분기보고서", "정기공시")
    assert judge(holder, disclosures=[before, after]) == MET
    assert judge(holder, disclosures=[before]) == UNMET
    assert judge(correction, disclosures=[fixed]) == MET
    assert judge(correction, disclosures=[disclosure(TODAY, "분기보고서", "정기공시")]) == UNMET


def test_days_since_approval() -> None:
    twenty: DaysSinceApproval = DaysSinceApproval(days=20)
    assert judge(twenty, days_since_approval=20) == MET
    assert judge(twenty, days_since_approval=19) == UNMET


def test_days_since_a_rule_ran() -> None:
    since_entry: DaysSinceRule = DaysSinceRule(rule="진입", days=20)
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    executed_19_before: dict[str, date] = {"진입": days[-20].day}
    executed_18_before: dict[str, date] = {"진입": days[-19].day}
    assert judge(since_entry, candles=days, executed=executed_19_before) == MET
    assert judge(since_entry, candles=days, executed=executed_18_before) == UNMET
    assert judge(since_entry, candles=days, executed={}) == UNMET
    assert judge(since_entry, candles=days, executed={"진입": TODAY}) == UNMET


def test_missing_values_give_unknown_with_the_reason() -> None:
    no_price: list[Missing] = [Missing("price", "unreachable")]
    no_daily: list[Missing] = [Missing("daily", "unreachable")]
    no_financials: list[Missing] = [Missing("financials", "no_dart_key")]
    inside: PriceRange = PriceRange(low=205_000, high=208_000)
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    margin: Financial = Financial(item="operating_margin", op="lt", value=30.0)
    assert judge(inside, price=None, missing=no_price) == Verdict("unknown", "price:unreachable")
    assert judge(streak, candles=[], missing=no_daily) == Verdict("unknown", "daily:unreachable")
    unknown_margin: Verdict = Verdict("unknown", "financials:no_dart_key")
    assert judge(margin, reports=[], missing=no_financials) == unknown_margin


@pytest.mark.parametrize(
    "condition",
    [
        Price(op="lte", target=StopPrice()),
        Close(op="lt", target=StopPrice()),
        Disclosure(type="largest_holder_change"),
        DaysSinceApproval(days=20),
        DaysSinceRule(rule="진입", days=20),
    ],
)
def test_a_condition_on_the_progress_needs_the_progress(condition: Condition) -> None:
    with pytest.raises(ValueError, match=condition.kind):
        judge_condition(condition, BASE, [condition])


def test_the_approval_day_comes_from_the_progress() -> None:
    holder: Disclosure = Disclosure(type="largest_holder_change")
    on_day: DisclosureRecord = disclosure(APPROVED_ON, "대량보유", "지분공시", True)
    assert judge(holder, disclosures=[on_day]) == MET
    later: date = APPROVED_ON + timedelta(days=1)
    assert judge(holder, disclosures=[on_day], approved_on=later) == UNMET


def test_too_few_candles_give_unknown() -> None:
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    verdict: Verdict = judge(streak, candles=candles_with_closes([216_000]))
    assert verdict == Verdict("unknown", "too_few_candles")


def test_only_an_item_below_daily_does_not_count_as_daily_missing() -> None:
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    below: list[Missing] = [Missing("daily.part", "unreachable")]
    verdict: Verdict = judge(streak, candles=candles_with_closes([216_000]), missing=below)
    assert verdict == Verdict("unknown", "too_few_candles")


def imported_modules(path: Path) -> list[tuple[str, list[str]]]:
    """(모듈, 가져온 이름들). 상대 import 는 모듈 이름 앞에 "." 을 붙인다."""
    tree: ast.Module = ast.parse(path.read_text())
    found: list[tuple[str, list[str]]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module: str = "." * node.level + (node.module or "")
            found.append((module, [alias.name for alias in node.names]))
        elif isinstance(node, ast.Import):
            found += [(alias.name, []) for alias in node.names]
    return found


def test_strategy_package_stays_pure() -> None:
    """strategy/ 는 collect/·broker.toss 의 값 타입·자기 자신만 가져오고 바깥과 시각을 모른다."""
    allowed: tuple[str, ...] = ("krx_trade_scenario.strategy", "krx_trade_scenario.collect")
    toss_values: set[str] = {"TossCandle", "TossPrice"}
    for path in STRATEGY_DIR.glob("*.py"):
        for module, names in imported_modules(path):
            assert not module.startswith("."), f"{path.name}: 상대 import {module}"
            if module == "krx_trade_scenario.broker.toss":
                assert set(names) <= toss_values, f"{path.name}: {names}"
            elif module.startswith("krx_trade_scenario"):
                assert module.startswith(allowed), f"{path.name}: {module}"
        text: str = path.read_text()
        for banned in ("httpx", "sqlalchemy", "datetime.now", "date.today", ".now("):
            assert banned not in text, f"{path.name}: {banned}"


def test_missing_close_or_volume_give_unknown() -> None:
    no_daily: list[Missing] = [Missing("daily", "unreachable")]
    below_stop: Close = Close(op="lt", target=StopPrice())
    assert judge(below_stop, close=None, missing=no_daily) == Verdict(
        "unknown", "daily:unreachable"
    )
    assert judge(Volume(shares=1), volume=None, missing=no_daily).outcome == "unknown"


def test_cumulative_basis_reads_the_cumulative_value() -> None:
    split: QuarterReport = QuarterReport(
        "2026Q3", "latest", {"revenue": Amount(10, 30)}, (None, None)
    )
    assert (
        judge(Financial(item="revenue", op="gte", value=30, basis="cumulative"), reports=[split])
        == MET
    )
    assert judge(Financial(item="revenue", op="gte", value=30), reports=[split]) == UNMET


def test_financial_unknown_names_the_missing_item_of_that_quarter() -> None:
    reasons: list[Missing] = [
        Missing("financials.2026Q2.receivables", "not_in_report"),
        Missing("financials.2026Q3.operating_income", "no_previous_report"),
    ]
    latest: QuarterReport = report("latest", {})
    grew: FinancialVsYearAgo = FinancialVsYearAgo(item="operating_income", op="gte")
    verdict: Verdict = judge(grew, reports=[latest], missing=reasons)
    assert verdict == Verdict("unknown", "financials.2026Q3.operating_income:no_previous_report")


def receivables_quarter(balances: dict[str, int], cash_flow: int) -> QuarterFigures:
    """매출 1,000, 영업이익 100 인 분기. balances 는 매출채권 계정 → 잔액."""
    values: dict[str, Amount] = {
        "revenue": Amount(1000, 1000),
        "operating_income": Amount(100, 100),
        "operating_cash_flow": Amount(cash_flow, cash_flow),
        "receivables": Amount(next(iter(balances.values())), next(iter(balances.values()))),
    }
    return QuarterFigures(values, (10.0, 10.0), [], balances)


def judge_receivables(
    latest: dict[str, int], year_ago: dict[str, int], condition: Condition | None = None
) -> Verdict:
    """현금흐름은 나빠진 두 분기에서 매출채권만 바꿔 본다. 조건이 없으면 이익의 현금 전환."""
    figures: dict[Quarter, QuarterFigures] = {
        Quarter(2026, 3): receivables_quarter(latest, 50),
        Quarter(2025, 3): receivables_quarter(year_ago, 80),
    }
    reports, _ = quarter_reports(figures, Quarter(2026, 3))
    return judge(condition or CashConversionWorse(), reports=reports)


FIRST: str = "ifrs-full_CurrentTradeReceivables"
FOURTH: str = "ifrs-full_TradeAndOtherCurrentReceivables"


def test_cash_conversion_compares_the_account_both_quarters_have() -> None:
    """첫째 계정끼리 섞어 보면 100 < 120 이라 불충족이지만, 함께 있는 넷째 계정은 150 > 120 이다."""
    assert judge_receivables({FIRST: 100, FOURTH: 150}, {FOURTH: 120}) == MET
    assert judge_receivables({FIRST: 130, FOURTH: 110}, {FOURTH: 120}) == UNMET


def test_cash_conversion_is_unknown_when_the_receivables_account_changed() -> None:
    changed: Verdict = Verdict("unknown", "receivables_account_changed")
    assert judge_receivables({FOURTH: 150}, {FIRST: 90}) == changed
    assert judge_receivables({FIRST: 90}, {FOURTH: 150}) == changed


def test_receivables_against_a_year_ago_need_the_same_account() -> None:
    grew: FinancialVsYearAgo = FinancialVsYearAgo(item="receivables", op="gte")
    changed: Verdict = Verdict("unknown", "receivables_account_changed")
    assert judge_receivables({FOURTH: 150}, {FIRST: 90}, grew) == changed
    assert judge_receivables({FOURTH: 150}, {FOURTH: 120}, grew) == MET


def test_cash_conversion_edges() -> None:
    worse: CashConversionWorse = CashConversionWorse()
    base: dict[str, int] = {
        "revenue": 1000,
        "receivables": 100,
        "operating_cash_flow": 80,
        "operating_income": 100,
    }
    only_cash: dict[str, int] = {**base, "operating_cash_flow": 50}
    loss_now: dict[str, int] = {**base, "receivables": 150, "operating_income": 0}
    assert judge(worse, reports=cash_reports(only_cash, base)) == UNMET
    assert judge(worse, reports=cash_reports(loss_now, base)) == UNMET
    no_financials: list[Missing] = [Missing("financials", "no_dart_key")]
    assert judge(worse, reports=[], missing=no_financials).outcome == "unknown"


def test_disclosure_edges() -> None:
    holder: Disclosure = Disclosure(type="largest_holder_change")
    correction: Disclosure = Disclosure(type="periodic_correction")
    same_day: DisclosureRecord = disclosure(APPROVED_ON, "대량보유", "지분공시", True)
    not_periodic: DisclosureRecord = disclosure(TODAY, "[정정]주요사항보고서", "주요사항보고")
    assert judge(holder, disclosures=[same_day]) == MET
    assert judge(correction, disclosures=[not_periodic]) == UNMET
    no_list: list[Missing] = [Missing("disclosures", "dart_unreachable")]
    assert judge(holder, missing=no_list) == Verdict("unknown", "disclosures:dart_unreachable")


def test_days_since_a_rule_without_enough_candles_is_unknown() -> None:
    since_entry: DaysSinceRule = DaysSinceRule(rule="진입", days=20)
    no_daily: list[Missing] = [Missing("daily", "unreachable")]
    ran: dict[str, date] = {"진입": TODAY - timedelta(days=40)}
    assert judge(since_entry, candles=[], executed=ran, missing=no_daily).outcome == "unknown"
    assert judge(since_entry, executed=ran) == Verdict("unknown", "too_few_candles")


def test_candles_on_or_after_today_are_ignored() -> None:
    since_entry: DaysSinceRule = DaysSinceRule(rule="진입", days=20)
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    later: list[TossCandle] = [candle(TODAY + timedelta(days=i), 206_000) for i in range(3)]
    executed_18_before: dict[str, date] = {"진입": days[-19].day}
    assert judge(since_entry, candles=days + later, executed=executed_18_before) == UNMET
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=2)
    high_later: list[TossCandle] = [candle(TODAY, 220_000)]
    assert judge(streak, close=216_000, candles=days + high_later) == UNMET


def flow_rows(*nets: tuple[int, int], last_day: date = TODAY - timedelta(days=1)) -> list[Flow]:
    """(외국인, 기관) 순매수를 오래된 날부터. 마지막 줄이 last_day 다."""
    first: date = last_day - timedelta(days=len(nets) - 1)
    return [Flow(first + timedelta(days=i), f, n) for i, (f, n) in enumerate(nets)]


FOREIGN_3: NetSellStreak = NetSellStreak(investor="foreign", days=3)
INSTITUTION_3: NetSellStreak = NetSellStreak(investor="institution", days=3)


def test_three_days_of_foreign_net_selling() -> None:
    selling: list[Flow] = flow_rows((500, 1), (-1, 1), (-200, 1), (-3_000, 1))
    assert judge(FOREIGN_3, flows=selling) == MET


def test_a_zero_or_buying_day_breaks_the_streak() -> None:
    with_zero: list[Flow] = flow_rows((-1, 0), (0, 0), (-1, 0))
    with_buying: list[Flow] = flow_rows((-1, 0), (-1, 0), (5, 0))
    assert judge(FOREIGN_3, flows=with_zero) == UNMET
    assert judge(FOREIGN_3, flows=with_buying) == UNMET


def test_todays_row_is_not_counted() -> None:
    """오늘 날짜 줄은 장중 잠정치일 수 있어 세지 않는다 (#101 에서 확정할 기준)."""
    two_days_and_today: list[Flow] = flow_rows((5, 0), (-1, 0), (-1, 0), (-1, 0), last_day=TODAY)
    assert judge(FOREIGN_3, flows=two_days_and_today) == UNMET
    buying_today: list[Flow] = flow_rows((-1, 0), (-1, 0), (-1, 0), (9, 0), last_day=TODAY)
    assert judge(FOREIGN_3, flows=buying_today) == MET


def test_institutions_are_judged_the_same_way() -> None:
    assert judge(INSTITUTION_3, flows=flow_rows((9, -1), (9, -2), (9, -3))) == MET
    assert judge(INSTITUTION_3, flows=flow_rows((-9, -1), (-9, 0), (-9, -3))) == UNMET


def test_missing_or_too_few_flows_give_unknown() -> None:
    no_flows: list[Missing] = [Missing("flows", "naver_unreachable")]
    expected: Verdict = Verdict("unknown", "flows:naver_unreachable")
    assert judge(FOREIGN_3, flows=[], missing=no_flows) == expected
    two_days: list[Flow] = flow_rows((-1, 0), (-1, 0))
    assert judge(FOREIGN_3, flows=two_days) == Verdict("unknown", "flows_missing_day")
    selling: list[Flow] = flow_rows((-1, 0), (-1, 0), (-1, 0))
    assert judge(FOREIGN_3, flows=selling, missing=no_flows) == expected


def test_flows_out_of_order_are_sorted_by_day() -> None:
    newest_first: list[Flow] = list(reversed(flow_rows((5, 0), (-1, 0), (-1, 0), (-1, 0))))
    assert judge(FOREIGN_3, flows=newest_first) == MET


def test_unknown_without_a_recorded_reason_says_no_value() -> None:
    assert judge(PriceRange(low=1, high=2), price=None) == Verdict("unknown", "no_value")


def test_flows_that_stop_early_or_skip_a_day_are_unknown() -> None:
    """일봉에는 어제까지 있는데 수급이 그제에서 멈췄거나, 중간 하루가 빠졌다."""
    stale: list[Flow] = flow_rows((-1, 0), (-1, 0), (-1, 0), last_day=TODAY - timedelta(days=2))
    gap: list[Flow] = [row for i, row in enumerate(flow_rows((-1, 0), (-1, 0), (-1, 0))) if i != 1]
    assert judge(FOREIGN_3, flows=stale) == Verdict("unknown", "flows_missing_day")
    assert judge(FOREIGN_3, flows=gap) == Verdict("unknown", "flows_missing_day")


def test_rows_from_today_on_are_ignored() -> None:
    """오늘 줄을 빼면 이틀만 남는 경우, 그리고 놓친 날을 다시 판정할 때 그 뒤 줄이 섞인 경우."""
    two_and_today: list[Flow] = flow_rows((-1, 0), (-1, 0), (-1, 0), last_day=TODAY)
    assert judge(FOREIGN_3, flows=two_and_today) == Verdict("unknown", "flows_missing_day")
    later: list[Flow] = [Flow(TODAY + timedelta(days=1), 9, 9)]
    assert judge(FOREIGN_3, flows=flow_rows((-1, 0), (-1, 0), (-1, 0)) + later) == MET


def test_one_day_streak() -> None:
    one_day: NetSellStreak = NetSellStreak(investor="foreign", days=1)
    assert judge(one_day, flows=flow_rows((5, 0), (-1, 0))) == MET
    assert judge(one_day, flows=flow_rows((-5, 0), (1, 0))) == UNMET
