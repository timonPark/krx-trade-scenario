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
from krx_trade_scenario.strategy.conditions import (
    JudgingData,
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

Outcome = Literal["pass", "fail", "unknown"]
# 1번 추세: 60·120일 평균과 20거래일 전의 60일 평균. 120 + 20 = 140개의 끝난 일봉이 필요하다.
TREND_CANDLES: int = 140
SLOPE_DAYS: int = 20
# 5번 공시: 최근 20거래일 안에 제목에 이 낱말이 든 공시가 있으면 사지 않는다.
NEW_SHARE_DAYS: int = 20
NEW_SHARE_TITLES: tuple[str, ...] = (
    "유상증자결정",
    "전환사채권발행결정",
    "신주인수권부사채권발행결정",
)


@dataclass(frozen=True)
class Criterion:
    """기준 하나의 결과. 확인 못 함이면 reason 에 이유가 있다."""

    name: str
    outcome: Outcome
    reason: str | None = None


@dataclass(frozen=True)
class Eligibility:
    """기준마다의 결과와, 모두 통과했는지."""

    criteria: list[Criterion]
    eligible: bool


def criterion_from(name: str, verdict: Verdict, met_means: Outcome) -> Criterion:
    """조건 판정의 결과를 기준의 결과로. met_means 는 조건이 충족했을 때의 결과다."""
    if verdict.outcome == "unknown":
        return Criterion(name, "unknown", verdict.reason)
    met: bool = verdict.outcome == "met"
    other: Outcome = "fail" if met_means == "pass" else "pass"
    return Criterion(name, met_means if met else other)


def trend(data: JudgingData) -> Criterion:
    """어제 종가 > 60일 평균 > 120일 평균이고, 60일 평균이 20거래일 전보다 높다."""
    past: list[TossCandle] = past_candles(data)
    if len(past) < TREND_CANDLES:
        return Criterion("trend", "unknown", too_few_candles_verdict(data).reason)
    ma60: float | None = moving_average(past, 60)
    ma120: float | None = moving_average(past, 120)
    ma60_before: float | None = moving_average(past[:-SLOPE_DAYS], 60)
    if ma60 is None or ma120 is None or ma60_before is None:
        return Criterion("trend", "unknown", "too_few_candles")
    rising: bool = past[-1].close > ma60 > ma120 and ma60 > ma60_before
    return Criterion("trend", "pass" if rising else "fail")


def earnings(data: JudgingData) -> Criterion:
    """최근 분기 영업이익(단독)이 0 보다 크고 전년 같은 분기 이상."""
    conditions: list[Condition] = [
        Financial(item="operating_income", op="gte", value=1),
        FinancialVsYearAgo(item="operating_income", op="gte"),
    ]
    verdicts: list[Verdict] = [judge_condition(c, data, conditions) for c in conditions]
    if any(v.outcome == "unmet" for v in verdicts):
        return Criterion("earnings", "fail")
    unknown: list[Verdict] = [v for v in verdicts if v.outcome == "unknown"]
    return (
        Criterion("earnings", "unknown", unknown[0].reason)
        if unknown
        else Criterion("earnings", "pass")
    )


def cash_conversion(data: JudgingData) -> Criterion:
    """이익의 현금 전환이 나빠졌으면 불통과."""
    worse: CashConversionWorse = CashConversionWorse()
    return criterion_from("cash_conversion", judge_condition(worse, data, [worse]), "fail")


def foreign_selling(data: JudgingData) -> Criterion:
    """외국인이 3거래일 연속 순매도했으면 불통과."""
    selling: NetSellStreak = NetSellStreak(investor="foreign", days=3)
    return criterion_from("foreign_selling", judge_condition(selling, data, [selling]), "fail")


def new_shares(data: JudgingData) -> Criterion:
    """최근 20거래일(끝난 일봉 20개의 첫날부터 오늘까지)에 신주가 나오는 공시가 있으면 불통과."""
    if any(m.item == "disclosures" for m in data.missing):
        return Criterion("new_shares", "unknown", unknown_with_reason(data, "disclosures").reason)
    past: list[TossCandle] = past_candles(data)
    if len(past) < NEW_SHARE_DAYS:
        return Criterion("new_shares", "unknown", too_few_candles_verdict(data).reason)
    since: date = past[-NEW_SHARE_DAYS].day
    found: bool = any(
        since <= r.date <= data.today and any(t in r.title for t in NEW_SHARE_TITLES)
        for r in data.disclosures
    )
    return Criterion("new_shares", "fail" if found else "pass")


def judge_eligibility(data: JudgingData) -> Eligibility:
    """기본 안 2.1 의 1~5번. 하나라도 통과가 아니면(확인 못 함 포함) 사면 안 되는 종목."""
    criteria: list[Criterion] = [
        trend(data),
        earnings(data),
        cash_conversion(data),
        foreign_selling(data),
        new_shares(data),
    ]
    return Eligibility(criteria, all(c.outcome == "pass" for c in criteria))
