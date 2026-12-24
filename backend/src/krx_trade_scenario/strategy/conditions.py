"""조건 하나의 판정 (docs/TRD.md 5장 조건 표). 결과는 충족·불충족·확인 못 함.

값을 받지 못했으면(종목 자료의 Missing) 확인 못 함이고 이유가 붙는다.
0 이나 이전 값으로 판정하지 않는다.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from operator import ge, gt, le, lt
from typing import Literal

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount
from krx_trade_scenario.collect.indicators import compute_indicators
from krx_trade_scenario.collect.missing import (
    DAILY,
    DISCLOSURES,
    FINANCIALS,
    FLOWS,
    PRICE,
    Missing,
    exact_reason,
    financial_item,
    reason_for,
)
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
# 두 분기의 매출채권이 서로 다른 DART 계정에서 와 견줄 수 없다.
ACCOUNT_CHANGED: Verdict = Verdict("unknown", "receivables_account_changed")


@dataclass(frozen=True)
class MarketData:
    """그날의 종목 자료. collect/ 의 값이고, 날짜와 시점은 runner/ 가 넘긴다.

    close·volume 은 오늘 종가와 오늘 거래량이다: 15:19 면 그때의 현재가와 진행 중인 오늘 봉의
    거래량, 놓친 날을 다시 판정하면 그날 일봉의 값. candles 는 오늘 앞의 끝난 일봉(오래된 날부터).
    """

    timings: frozenset[Timing]
    today: date
    price: int | None
    close: int | None
    volume: int | None
    candles: list[TossCandle]
    reports: list[QuarterReport]
    disclosures: list[DisclosureRecord]
    flows: list[Flow]
    missing: list[Missing]


@dataclass(frozen=True)
class Progress:
    """진행 상태: 실행된 규칙과 그 날, 누적 매수액(원), 보유 수량, 진입 뒤 더 산 수량(증액분),
    지금 손절 가격, 승인일, 승인 뒤 날 수(부르는 쪽이 거래일로 센다)."""

    executed: dict[str, date]
    bought: int
    holding: int
    added: int
    stop_price: int
    approved_on: date
    days_since_approval: int


def verdict_of(ok: bool) -> Verdict:
    return MET if ok else UNMET


def unknown_of(missing: Missing) -> Verdict:
    return Verdict("unknown", f"{missing.item}:{missing.reason}")


def unknown_with_reason(data: MarketData, *items: str) -> Verdict:
    """받지 못한 항목 가운데 items(또는 그 아래 항목)의 이유. 없으면 no_value."""
    found: Missing | None = reason_for(data.missing, *items)
    return unknown_of(found) if found else Verdict("unknown", "no_value")


def past_candles(data: MarketData) -> list[TossCandle]:
    """오늘 앞의 끝난 일봉. 놓친 날을 다시 판정할 때 그 뒤 일봉이 섞여 와도 거른다."""
    return [c for c in data.candles if c.day < data.today]


def price_of(target: PriceTarget, progress: Progress) -> int:
    return progress.stop_price - target.minus if isinstance(target, StopPrice) else target


def judge_price_range(condition: PriceRange, data: MarketData) -> Verdict:
    if data.price is None:
        return unknown_with_reason(data, PRICE)
    return verdict_of(condition.low <= data.price <= condition.high)


def judge_price(condition: Price, data: MarketData, progress: Progress) -> Verdict:
    if data.price is None:
        return unknown_with_reason(data, PRICE)
    return verdict_of(COMPARE[condition.op](data.price, price_of(condition.target, progress)))


def judge_close(condition: Close, data: MarketData, progress: Progress) -> Verdict:
    if data.close is None:
        return unknown_with_reason(data, PRICE, DAILY)
    return verdict_of(COMPARE[condition.op](data.close, price_of(condition.target, progress)))


def judge_volume(condition: Volume, data: MarketData) -> Verdict:
    if data.volume is None:
        return unknown_with_reason(data, DAILY)
    return verdict_of(data.volume >= condition.shares)


def too_few_candles_verdict(data: MarketData) -> Verdict:
    if exact_reason(data.missing, DAILY):
        return unknown_with_reason(data, DAILY)
    return Verdict("unknown", "too_few_candles")


def judge_close_streak(condition: CloseStreak, data: MarketData) -> Verdict:
    """오늘 종가와 그 앞 days − 1 일의 종가가 모두 price 이상(또는 초과)."""
    if data.close is None:
        return unknown_with_reason(data, PRICE, DAILY)
    past: list[TossCandle] = past_candles(data)
    if len(past) < condition.days - 1:
        return too_few_candles_verdict(data)
    before: list[TossCandle] = past[len(past) - (condition.days - 1) :]
    closes: list[int] = [c.close for c in before] + [data.close]
    return verdict_of(all(COMPARE[condition.op](close, condition.price) for close in closes))


def breakout_candles(streak: CloseStreak, data: MarketData) -> list[TossCandle] | Verdict:
    """돌파일(오늘까지 끊기지 않고 이어진 연속의 첫날)까지의 끝난 일봉.

    연속이 오늘 시작했거나(끝난 일봉이 없다) 가진 일봉의 처음까지 이어져 첫날을 모르면 확인 못 함.
    """
    if data.close is None:
        return unknown_with_reason(data, PRICE, DAILY)
    past: list[TossCandle] = past_candles(data)
    if not COMPARE[streak.op](data.close, streak.price):
        return Verdict("unknown", "no_streak_today")
    start: int = len(past)
    while start > 0 and COMPARE[streak.op](past[start - 1].close, streak.price):
        start -= 1
    if start == len(past):
        return Verdict("unknown", "breakout_today")
    return too_few_candles_verdict(data) if start == 0 else past[: start + 1]


def indicator_candles(
    condition: Indicator, data: MarketData, siblings: list[Condition]
) -> list[TossCandle] | Verdict:
    """지표를 계산할 일봉.

    오늘이면 끝난 일봉 전부, 돌파일이면 같은 규칙의 연속 종가 조건이 시작된 날까지.
    """
    if condition.on == "today":
        return past_candles(data)
    streaks: list[CloseStreak] = [c for c in siblings if isinstance(c, CloseStreak)]
    if len(streaks) != 1:
        return Verdict("unknown", "needs_one_streak_condition")
    return breakout_candles(streaks[0], data)


def judge_indicator(condition: Indicator, data: MarketData, siblings: list[Condition]) -> Verdict:
    """그날까지의 끝난 일봉으로 계산한 지표. on=streak_start 면 돌파일의 값."""
    candles: list[TossCandle] | Verdict = indicator_candles(condition, data, siblings)
    if isinstance(candles, Verdict):
        return candles
    value: float | None = vars(compute_indicators(candles)[0])[condition.name] if candles else None
    if value is None:
        return too_few_candles_verdict(data)
    return verdict_of(COMPARE[condition.op](value, condition.value))


def report_of(data: MarketData, period: Period) -> QuarterReport | None:
    return next((r for r in data.reports if r.period == period), None)


def quarter_value(report: QuarterReport | None, item: str, standalone: bool = True) -> float | None:
    """분기 값. 영업이익률은 margin, 그 밖은 values 의 단독 또는 누적."""
    if report is None:
        return None
    if item == "operating_margin":
        return report.margin[0 if standalone else 1]
    amount: Amount | None = report.values.get(item)
    if amount is None:
        return None
    return amount.standalone if standalone else amount.cumulative


def financial_unknown(data: MarketData, report: QuarterReport | None, item: str) -> Verdict:
    """그 분기·그 항목의 받지 못한 이유를 먼저, 없으면 그 분기, 없으면 재무 전체의 이유."""
    label: str | None = report.quarter if report else None
    keys: list[str] = [financial_item(label, item), financial_item(label)] if label else []
    for key in [*keys, FINANCIALS]:
        found: Missing | None = exact_reason(data.missing, key)
        if found is not None:
            return unknown_of(found)
    return unknown_with_reason(data, FINANCIALS)


def judge_financial(condition: Financial, data: MarketData) -> Verdict:
    standalone: bool = condition.basis == "standalone"
    latest: QuarterReport | None = report_of(data, "latest")
    value: float | None = quarter_value(latest, condition.item, standalone)
    if value is None:
        return financial_unknown(data, latest, condition.item)
    return verdict_of(COMPARE[condition.op](value, condition.value))


def receivables_account_changed(data: MarketData) -> bool:
    """최근 분기와 전년 같은 분기의 매출채권이 서로 다른 계정에서 왔다."""
    accounts: set[str | None] = {
        report.receivables_account for report in data.reports if report.period != "previous"
    }
    return len(accounts) > 1


def judge_vs_year_ago(condition: FinancialVsYearAgo, data: MarketData) -> Verdict:
    latest_report: QuarterReport | None = report_of(data, "latest")
    year_ago_report: QuarterReport | None = report_of(data, "year_ago")
    latest: float | None = quarter_value(latest_report, condition.item)
    year_ago: float | None = quarter_value(year_ago_report, condition.item)
    if latest is None:
        return financial_unknown(data, latest_report, condition.item)
    if year_ago is None:
        return financial_unknown(data, year_ago_report, condition.item)
    if condition.item == "receivables" and receivables_account_changed(data):
        return ACCOUNT_CHANGED
    return verdict_of(COMPARE[condition.op](latest, year_ago))


CASH_ITEMS: tuple[str, ...] = ("revenue", "receivables", "operating_cash_flow", "operating_income")


def cash_figures(report: QuarterReport | None) -> dict[str, float] | None:
    values: dict[str, float | None] = {item: quarter_value(report, item) for item in CASH_ITEMS}
    found: dict[str, float] = {k: v for k, v in values.items() if v is not None}
    return found if len(found) == len(CASH_ITEMS) else None


def cash_falls(latest: dict[str, float], year_ago: dict[str, float]) -> bool:
    """영업현금흐름 ÷ 영업이익이 줄었다. 영업이익이 0 이하인 분기가 있으면 줄었다고 보지 않는다."""
    if latest["operating_income"] <= 0 or year_ago["operating_income"] <= 0:
        return False
    ratio_now: float = latest["operating_cash_flow"] / latest["operating_income"]
    return ratio_now < year_ago["operating_cash_flow"] / year_ago["operating_income"]


def judge_cash_conversion(condition: CashConversionWorse, data: MarketData) -> Verdict:
    """최근 분기가 전년 같은 분기보다 매출채권 ÷ 매출은 높고 영업현금흐름 ÷ 영업이익은 낮다.

    매출채권의 계정이 다르면 뜻이 다른 금액이라 견주지 않는다.
    """
    latest: dict[str, float] | None = cash_figures(report_of(data, "latest"))
    year_ago: dict[str, float] | None = cash_figures(report_of(data, "year_ago"))
    if latest is None or year_ago is None:
        return unknown_with_reason(data, FINANCIALS)
    if receivables_account_changed(data):
        return ACCOUNT_CHANGED
    if latest["revenue"] == 0 or year_ago["revenue"] == 0:
        return Verdict("unknown", "zero_revenue")
    receivables_up: bool = (
        latest["receivables"] / latest["revenue"] > year_ago["receivables"] / year_ago["revenue"]
    )
    return verdict_of(receivables_up and cash_falls(latest, year_ago))


def matches_disclosure_type(record: DisclosureRecord, condition: Disclosure) -> bool:
    if condition.type == "largest_holder_change":
        return record.largest_holder_change
    return record.kind == PERIODIC_KIND and CORRECTION_MARK in record.title


def judge_disclosure(condition: Disclosure, data: MarketData, progress: Progress) -> Verdict:
    """승인일 이후(승인일 포함)에 나온 그 종류의 공시. 날짜만 있어 승인 당일 것도 센다."""
    if exact_reason(data.missing, DISCLOSURES):
        return unknown_with_reason(data, DISCLOSURES)
    found: bool = any(
        r.date >= progress.approved_on and matches_disclosure_type(r, condition)
        for r in data.disclosures
    )
    return verdict_of(found)


def judge_days_since_approval(
    condition: DaysSinceApproval, data: MarketData, progress: Progress
) -> Verdict:
    return verdict_of(progress.days_since_approval >= condition.days)


def judge_days_since_rule(
    condition: DaysSinceRule, data: MarketData, progress: Progress
) -> Verdict:
    """실행일 다음 날부터 오늘까지 센 거래일 ≥ days. 실행되지 않았으면 불충족."""
    ran: date | None = progress.executed.get(condition.rule)
    if ran is None or ran >= data.today:
        return UNMET
    past: list[TossCandle] = past_candles(data)
    if exact_reason(data.missing, DAILY) or not past or past[0].day > ran:
        return too_few_candles_verdict(data)
    passed: int = len([c for c in past if c.day > ran]) + 1
    return verdict_of(passed >= condition.days)


def judging_days(data: MarketData, count: int) -> list[date] | None:
    """순매도 연속을 볼 거래일: 끝난 일봉의 마지막 count 일. 오늘은 들어가지 않는다
    (장중에는 오늘 수급 줄이 없고, 이때 받은 전날 줄은 바뀌지 않는다. docs/naver-api.md 5절).
    모자라면 None.
    """
    past: list[TossCandle] = past_candles(data)
    return [c.day for c in past[-count:]] if len(past) >= count else None


def net_of(flow: Flow, investor: Literal["foreign", "institution"]) -> int:
    """그 투자자의 순매수(주). 음수면 순매도."""
    return flow.foreign_net if investor == "foreign" else flow.institution_net


def judge_net_sell_streak(condition: NetSellStreak, data: MarketData) -> Verdict:
    """최근 days 거래일(끝난 일봉의 날짜)의 순매수가 모두 음수(순매도). 0 은 순매도가 아니다.

    그 거래일 가운데 하루라도 수급 줄이 없으면(최근 날이 오래됐거나 중간이 빠짐) 확인 못 함이다.
    """
    if reason_for(data.missing, FLOWS):
        return unknown_with_reason(data, FLOWS)
    days: list[date] | None = judging_days(data, condition.days)
    if days is None:
        return too_few_candles_verdict(data)
    by_day: dict[date, Flow] = {f.day: f for f in data.flows}
    if any(day not in by_day for day in days):
        return Verdict("unknown", "flows_missing_day")
    return verdict_of(all(net_of(by_day[day], condition.investor) < 0 for day in days))


def judge_condition(
    condition: Condition,
    data: MarketData,
    siblings: list[Condition],
    progress: Progress | None = None,
) -> Verdict:
    """siblings 는 같은 규칙의 조건들 (돌파일 지표가 연속 종가 조건을 찾는다).

    진행 상태를 쓰는 조건(PROGRESS_JUDGES)을 progress 없이 부르면 코드의 실수라 ValueError 다.
    """
    if isinstance(condition, Indicator):
        return judge_indicator(condition, data, siblings)
    if condition.kind not in PROGRESS_JUDGES:
        return JUDGES[condition.kind](condition, data)
    if progress is None:
        raise ValueError(f"{condition.kind} 조건은 진행 상태가 필요하다")
    return PROGRESS_JUDGES[condition.kind](condition, data, progress)


JUDGES: dict[str, Callable[..., Verdict]] = {
    "price_range": judge_price_range,
    "close_streak": judge_close_streak,
    "volume": judge_volume,
    "financial": judge_financial,
    "financial_vs_year_ago": judge_vs_year_ago,
    "cash_conversion_worse": judge_cash_conversion,
    "net_sell_streak": judge_net_sell_streak,
}
# 손절가, 승인일, 실행된 규칙을 보는 조건.
PROGRESS_JUDGES: dict[str, Callable[..., Verdict]] = {
    "price": judge_price,
    "close": judge_close,
    "disclosure": judge_disclosure,
    "days_since_approval": judge_days_since_approval,
    "days_since_rule": judge_days_since_rule,
}
