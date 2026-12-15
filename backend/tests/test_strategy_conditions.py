"""조건 하나의 판정 (#102). 경계 값에서 충족·불충족·확인 못 함."""

import ast
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount
from krx_trade_scenario.collect.indicators import wilder_rsi
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, Period, QuarterReport
from krx_trade_scenario.strategy.conditions import JudgingData, Verdict, judge_condition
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


BASE: JudgingData = JudgingData(
    timings=frozenset({"intraday"}),
    today=TODAY,
    price=206_000,
    close=206_000,
    volume=500_000,
    stop_price=201_500,
    candles=candles_with_closes([206_000] * 30),
    reports=[],
    disclosures=[],
    flows=[],
    missing=[],
    approved_on=APPROVED_ON,
    days_since_approval=10,
    executed={},
)


def judge(condition: Condition, **changes: object) -> Verdict:
    return judge_condition(condition, replace(BASE, **changes), [condition])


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


def rising_then_flat() -> list[TossCandle]:
    """돌파일까지 오르고 그 뒤 하루 내린 일봉: 돌파일 RSI 와 어제 RSI 가 다르다."""
    zigzag: list[int] = [
        210_000,
        208_000,
        211_000,
        209_000,
        212_000,
        210_000,
        213_000,
        211_000,
        214_000,
        212_000,
        215_000,
        213_000,
        214_500,
        213_500,
        215_500,
    ]
    return candles_with_closes([*zigzag, 216_000, 220_000])


def test_indicator_on_the_streak_start_day() -> None:
    days: list[TossCandle] = rising_then_flat()
    start_rsi: float | None = wilder_rsi(days[:-1], 14)
    assert start_rsi is not None and start_rsi != wilder_rsi(days, 14)
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    for threshold, expected in ((start_rsi - 0.01, MET), (start_rsi, UNMET)):
        rsi: Indicator = Indicator(name="rsi14", op="gt", value=threshold, on="streak_start")
        verdict: Verdict = judge_condition(rsi, replace(BASE, candles=days), [streak, rsi])
        assert verdict == expected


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


def test_too_few_candles_give_unknown() -> None:
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    verdict: Verdict = judge(streak, candles=candles_with_closes([216_000]))
    assert verdict == Verdict("unknown", "too_few_candles")


def imported_modules(path: Path) -> list[str]:
    tree: ast.Module = ast.parse(path.read_text())
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
        elif isinstance(node, ast.Import):
            found += [alias.name for alias in node.names]
    return found


def test_strategy_package_stays_pure() -> None:
    """strategy/ 는 collect/·broker.toss(값 타입)·자기 자신만 가져오고 바깥과 시각을 모른다."""
    allowed: tuple[str, ...] = (
        "krx_trade_scenario.strategy",
        "krx_trade_scenario.collect",
        "krx_trade_scenario.broker.toss",
    )
    for path in STRATEGY_DIR.glob("*.py"):
        project: list[str] = [
            m for m in imported_modules(path) if m.startswith("krx_trade_scenario")
        ]
        assert all(m.startswith(allowed) for m in project), path.name
        text: str = path.read_text()
        for banned in ("httpx", "sqlalchemy", "datetime.now", "date.today", ".now("):
            assert banned not in text, f"{path.name}: {banned}"
