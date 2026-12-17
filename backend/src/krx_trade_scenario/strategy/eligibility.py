"""사도 되는 종목 판정: 기본 안 2.1 의 1~5번 (docs/strategy/strategy-basis-v2.md).

2·3·4번은 조건 판정(conditions.judge_condition)을 그대로 부른다.
같은 기준을 두 곳에서 계산하지 않는다.
확인 못 한 기준이 있으면 사면 안 되는 종목으로 본다.
"""

from dataclasses import dataclass
from datetime import date
from typing import Literal

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.indicators import moving_average
from krx_trade_scenario.collect.missing import DAILY, DISCLOSURES, exact_reason
from krx_trade_scenario.strategy.conditions import (
    MarketData,
    Verdict,
    judge_condition,
    past_candles,
    too_few_candles_verdict,
    unknown_with_reason,
)
from krx_trade_scenario.strategy.model import (
    CashConversionWorse,
    Condition,
    Financial,
    FinancialVsYearAgo,
    NetSellStreak,
)

CriterionOutcome = Literal["pass", "fail", "unknown"]
# 1번 추세에 필요한 끝난 일봉: 120일 평균에 120개, 20거래일 전의 60일 평균에 80개. 큰 쪽이 120.
TREND_CANDLES: int = 120
SLOPE_DAYS: int = 20
# 5번 공시: 최근 20거래일 안에 제목에 이 낱말이 든 공시가 있으면 사지 않는다.
# 유무상증자는 유상증자를 포함한다 (#106 리뷰에서 더함).
NEW_SHARE_DAYS: int = 20
NEW_SHARE_TITLES: tuple[str, ...] = (
    "유상증자결정",
    "유무상증자결정",
    "전환사채권발행결정",
    "신주인수권부사채권발행결정",
)


@dataclass(frozen=True)
class Criterion:
    """기준 하나의 결과. 확인 못 함이면 reason 에 이유가 있다."""

    name: str
    outcome: CriterionOutcome
    reason: str | None = None


@dataclass(frozen=True)
class Eligibility:
    """기준마다의 결과와, 모두 통과했는지."""

    criteria: list[Criterion]
    eligible: bool


def fail_when_met(name: str, verdict: Verdict) -> Criterion:
    """조건이 충족하면 불통과, 불충족이면 통과, 확인 못 함이면 확인 못 함 (이유를 넘긴다)."""
    if verdict.outcome == "unknown":
        return Criterion(name, "unknown", verdict.reason)
    return Criterion(name, "fail" if verdict.outcome == "met" else "pass")


def candles_unknown(data: MarketData, needed: int) -> str | None:
    """일봉을 받지 못했거나 끝난 일봉이 needed 개보다 적으면 그 이유. 충분하면 None."""
    past: list[TossCandle] = past_candles(data)
    if exact_reason(data.missing, DAILY) or len(past) < needed:
        return too_few_candles_verdict(data).reason
    return None


def judge_trend(data: MarketData) -> Criterion:
    """어제 종가 > 60일 평균 > 120일 평균이고, 60일 평균이 20거래일 전보다 높다."""
    reason: str | None = candles_unknown(data, TREND_CANDLES)
    if reason is not None:
        return Criterion("trend", "unknown", reason)
    past: list[TossCandle] = past_candles(data)
    ma60: float = moving_average(past, 60) or 0
    ma120: float = moving_average(past, 120) or 0
    ma60_before: float = moving_average(past[:-SLOPE_DAYS], 60) or 0
    rising: bool = past[-1].close > ma60 > ma120 and ma60 > ma60_before
    return Criterion("trend", "pass" if rising else "fail")


def judge_earnings(data: MarketData) -> Criterion:
    """최근 분기 영업이익(단독)이 0 보다 크고 전년 같은 분기 이상.

    "0 보다 크다"는 금액이 원 단위 정수라 "1원 이상"으로 적는다 (재무 조건의 비교가 이상·미만뿐).
    """
    conditions: list[Condition] = [
        Financial(item="operating_income", op="gte", value=1),
        FinancialVsYearAgo(item="operating_income", op="gte"),
    ]
    verdicts: list[Verdict] = [judge_condition(c, data, conditions) for c in conditions]
    if any(v.outcome == "unmet" for v in verdicts):
        return Criterion("earnings", "fail")
    unknown: list[Verdict] = [v for v in verdicts if v.outcome == "unknown"]
    if unknown:
        return Criterion("earnings", "unknown", unknown[0].reason)
    return Criterion("earnings", "pass")


def judge_cash_conversion(data: MarketData) -> Criterion:
    """이익의 현금 전환이 나빠졌으면 불통과."""
    worse: CashConversionWorse = CashConversionWorse()
    return fail_when_met("cash_conversion", judge_condition(worse, data, [worse]))


def judge_foreign_selling(data: MarketData) -> Criterion:
    """외국인이 3거래일 연속 순매도했으면 불통과."""
    selling: NetSellStreak = NetSellStreak(investor="foreign", days=3)
    return fail_when_met("foreign_selling", judge_condition(selling, data, [selling]))


def judge_new_shares(data: MarketData) -> Criterion:
    """최근 20거래일(끝난 일봉 20개의 첫날부터 오늘까지)에 신주가 나오는 공시가 있으면 불통과."""
    if exact_reason(data.missing, DISCLOSURES):
        return Criterion("new_shares", "unknown", unknown_with_reason(data, DISCLOSURES).reason)
    reason: str | None = candles_unknown(data, NEW_SHARE_DAYS)
    if reason is not None:
        return Criterion("new_shares", "unknown", reason)
    since: date = past_candles(data)[-NEW_SHARE_DAYS].day
    found: bool = any(
        since <= r.date <= data.today and any(t in r.title for t in NEW_SHARE_TITLES)
        for r in data.disclosures
    )
    return Criterion("new_shares", "fail" if found else "pass")


def judge_eligibility(market: MarketData) -> Eligibility:
    """기본 안 2.1 의 1~5번. 하나라도 통과가 아니면(확인 못 함 포함) 사면 안 되는 종목."""
    criteria: list[Criterion] = [
        judge_trend(market),
        judge_earnings(market),
        judge_cash_conversion(market),
        judge_foreign_selling(market),
        judge_new_shares(market),
    ]
    return Eligibility(criteria, all(c.outcome == "pass" for c in criteria))
