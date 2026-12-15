"""조건 하나의 판정 (docs/TRD.md 5장 조건 표). 결과는 충족·불충족·확인 못 함.

값을 받지 못했으면(판정 자료의 Missing) 확인 못 함이고 이유가 붙는다.
0 이나 이전 값으로 판정하지 않는다.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from operator import ge, gt, le, lt
from typing import Literal

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.indicators import compute_indicators
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, Period, QuarterReport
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
    PriceTarget,
    StopPrice,
    Timing,
    Volume,
)

Outcome = Literal["met", "unmet", "unknown"]
COMPARE: dict[str, Callable[[float, float], bool]] = {"gte": ge, "lte": le, "gt": gt, "lt": lt}
PERIODIC_KIND: str = "정기공시"
CORRECTION_MARK: str = "정정"


@dataclass(frozen=True)
class Verdict:
    outcome: Outcome
    reason: str | None = None


MET: Verdict = Verdict("met")
UNMET: Verdict = Verdict("unmet")


@dataclass(frozen=True)
class JudgingData:
    """판정 자료. collect/ 의 값과 전략의 진행 상태. 날짜와 시점은 runner/ 가 넘긴다.

    close·volume 은 오늘 종가와 오늘 거래량이다: 15:19 면 그때의 현재가와 진행 중인 오늘 봉의
    거래량, 놓친 날을 다시 판정하면 그날 일봉의 값. candles 는 오늘 앞의 끝난 일봉(오래된 날부터).
    """

    timings: frozenset[Timing]
    today: date
    price: int | None
    close: int | None
    volume: int | None
    stop_price: int
    candles: list[TossCandle]
    reports: list[QuarterReport]
    disclosures: list[DisclosureRecord]
    flows: list[Flow]
    missing: list[Missing]
    approved_on: date
    days_since_approval: int
    executed: dict[str, date]


def verdict_of(ok: bool) -> Verdict:
    return MET if ok else UNMET


def unknown(data: JudgingData, *items: str) -> Verdict:
    """받지 못한 항목 가운데 items(또는 그 아래 항목)의 이유. 없으면 no_value."""
    for missing in data.missing:
        if any(missing.item == i or missing.item.startswith(f"{i}.") for i in items):
            return Verdict("unknown", f"{missing.item}:{missing.reason}")
    return Verdict("unknown", "no_value")


def price_of(target: PriceTarget, data: JudgingData) -> int:
    return data.stop_price - target.minus if isinstance(target, StopPrice) else target


def judge_price_range(condition: PriceRange, data: JudgingData) -> Verdict:
    if data.price is None:
        return unknown(data, "price")
    return verdict_of(condition.low <= data.price <= condition.high)


def judge_price(condition: Price, data: JudgingData) -> Verdict:
    if data.price is None:
        return unknown(data, "price")
    return verdict_of(COMPARE[condition.op](data.price, price_of(condition.target, data)))


def judge_close(condition: Close, data: JudgingData) -> Verdict:
    if data.close is None:
        return unknown(data, "price", "daily")
    return verdict_of(COMPARE[condition.op](data.close, price_of(condition.target, data)))


def judge_volume(condition: Volume, data: JudgingData) -> Verdict:
    if data.volume is None:
        return unknown(data, "daily")
    return verdict_of(data.volume >= condition.shares)


def earlier_days(data: JudgingData, count: int) -> list[TossCandle] | None:
    """오늘 앞의 끝난 일봉 count 개. 모자라면 None."""
    if count == 0:
        return []
    return data.candles[-count:] if len(data.candles) >= count else None


def candles_short(data: JudgingData) -> Verdict:
    has_reason: bool = any(m.item == "daily" for m in data.missing)
    return unknown(data, "daily") if has_reason else Verdict("unknown", "too_few_candles")


def judge_close_streak(condition: CloseStreak, data: JudgingData) -> Verdict:
    """오늘 종가와 그 앞 days − 1 일의 종가가 모두 price 이상(또는 초과)."""
    if data.close is None:
        return unknown(data, "price", "daily")
    before: list[TossCandle] | None = earlier_days(data, condition.days - 1)
    if before is None:
        return candles_short(data)
    closes: list[int] = [c.close for c in before] + [data.close]
    return verdict_of(all(COMPARE[condition.op](close, condition.price) for close in closes))


def candles_until_streak_start(siblings: list[Condition], data: JudgingData) -> list[TossCandle]:
    """같은 규칙의 연속 종가 조건이 시작된 날(돌파일)까지의 일봉.

    돌파일이 오늘이거나 연속 종가 조건이 없으면 빈 목록 (계산할 끝난 일봉이 없다).
    """
    streaks: list[CloseStreak] = [c for c in siblings if isinstance(c, CloseStreak)]
    if not streaks or streaks[0].days < 2 or len(data.candles) < streaks[0].days - 1:
        return []
    return data.candles[: len(data.candles) - (streaks[0].days - 1) + 1]


def judge_indicator(condition: Indicator, data: JudgingData, siblings: list[Condition]) -> Verdict:
    """그날까지의 끝난 일봉으로 계산한 지표. on=streak_start 면 돌파일의 값."""
    today: bool = condition.on == "today"
    candles: list[TossCandle] = (
        data.candles if today else candles_until_streak_start(siblings, data)
    )
    value: float | None = vars(compute_indicators(candles)[0])[condition.name] if candles else None
    if value is None:
        return candles_short(data)
    return verdict_of(COMPARE[condition.op](value, condition.value))


def report_of(data: JudgingData, period: Period) -> QuarterReport | None:
    return next((r for r in data.reports if r.period == period), None)


def figure(report: QuarterReport | None, item: str, standalone: bool = True) -> float | None:
    """분기 값. 영업이익률은 margin, 그 밖은 values 의 단독 또는 누적."""
    if report is None:
        return None
    if item == "operating_margin":
        return report.margin[0 if standalone else 1]
    amount: object = report.values.get(item)
    value: int | None = getattr(amount, "standalone" if standalone else "cumulative", None)
    return value


def judge_financial(condition: Financial, data: JudgingData) -> Verdict:
    standalone: bool = condition.basis == "standalone"
    value: float | None = figure(report_of(data, "latest"), condition.item, standalone)
    if value is None:
        return unknown(data, "financials")
    return verdict_of(COMPARE[condition.op](value, condition.value))


def judge_vs_year_ago(condition: FinancialVsYearAgo, data: JudgingData) -> Verdict:
    latest: float | None = figure(report_of(data, "latest"), condition.item)
    year_ago: float | None = figure(report_of(data, "year_ago"), condition.item)
    if latest is None or year_ago is None:
        return unknown(data, "financials")
    return verdict_of(COMPARE[condition.op](latest, year_ago))


CASH_ITEMS: tuple[str, ...] = ("revenue", "receivables", "operating_cash_flow", "operating_income")


def cash_figures(report: QuarterReport | None) -> dict[str, float] | None:
    values: dict[str, float | None] = {item: figure(report, item) for item in CASH_ITEMS}
    found: dict[str, float] = {k: v for k, v in values.items() if v is not None}
    return found if len(found) == len(CASH_ITEMS) else None


def cash_falls(latest: dict[str, float], year_ago: dict[str, float]) -> bool:
    """영업현금흐름 ÷ 영업이익이 줄었다. 영업이익이 0 이하인 분기가 있으면 줄었다고 보지 않는다."""
    if latest["operating_income"] <= 0 or year_ago["operating_income"] <= 0:
        return False
    ratio_now: float = latest["operating_cash_flow"] / latest["operating_income"]
    return ratio_now < year_ago["operating_cash_flow"] / year_ago["operating_income"]


def judge_cash_conversion(condition: CashConversionWorse, data: JudgingData) -> Verdict:
    """최근 분기가 전년 같은 분기보다 매출채권 ÷ 매출은 높고 영업현금흐름 ÷ 영업이익은 낮다."""
    latest: dict[str, float] | None = cash_figures(report_of(data, "latest"))
    year_ago: dict[str, float] | None = cash_figures(report_of(data, "year_ago"))
    if latest is None or year_ago is None:
        return unknown(data, "financials")
    if latest["revenue"] == 0 or year_ago["revenue"] == 0:
        return Verdict("unknown", "zero_revenue")
    receivables_up: bool = (
        latest["receivables"] / latest["revenue"] > year_ago["receivables"] / year_ago["revenue"]
    )
    return verdict_of(receivables_up and cash_falls(latest, year_ago))


def is_kind(record: DisclosureRecord, condition: Disclosure) -> bool:
    if condition.type == "largest_holder_change":
        return record.largest_holder_change
    return record.kind == PERIODIC_KIND and CORRECTION_MARK in record.title


def judge_disclosure(condition: Disclosure, data: JudgingData) -> Verdict:
    """승인일 이후(승인일 포함)에 나온 그 종류의 공시. 날짜만 있어 승인 당일 것도 센다."""
    if any(m.item == "disclosures" for m in data.missing):
        return unknown(data, "disclosures")
    found: bool = any(
        r.date >= data.approved_on and is_kind(r, condition) for r in data.disclosures
    )
    return verdict_of(found)


def judge_days_since_approval(condition: DaysSinceApproval, data: JudgingData) -> Verdict:
    return verdict_of(data.days_since_approval >= condition.days)


def judge_days_since_rule(condition: DaysSinceRule, data: JudgingData) -> Verdict:
    """실행일 다음 날부터 오늘까지 센 거래일 ≥ days. 실행되지 않았으면 불충족."""
    ran: date | None = data.executed.get(condition.rule)
    if ran is None or ran >= data.today:
        return UNMET
    passed: int = len([c for c in data.candles if c.day > ran]) + 1
    return verdict_of(passed >= condition.days)


def judge_net_sell_streak(condition: NetSellStreak, data: JudgingData) -> Verdict:
    """#104 에서 만든다. 그 전에는 확인 못 함이라 이 조건을 가진 규칙은 행동하지 않는다."""
    return Verdict("unknown", "judged_in_104")


def judge_condition(condition: Condition, data: JudgingData, siblings: list[Condition]) -> Verdict:
    """siblings 는 같은 규칙의 조건들 (돌파일 지표가 연속 종가 조건을 찾는다)."""
    if isinstance(condition, Indicator):
        return judge_indicator(condition, data, siblings)
    return JUDGES[condition.kind](condition, data)


JUDGES: dict[str, Callable[..., Verdict]] = {
    "price_range": judge_price_range,
    "price": judge_price,
    "close": judge_close,
    "close_streak": judge_close_streak,
    "volume": judge_volume,
    "financial": judge_financial,
    "financial_vs_year_ago": judge_vs_year_ago,
    "cash_conversion_worse": judge_cash_conversion,
    "disclosure": judge_disclosure,
    "days_since_approval": judge_days_since_approval,
    "days_since_rule": judge_days_since_rule,
    "net_sell_streak": judge_net_sell_streak,
}
