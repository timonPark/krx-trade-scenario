"""한 번의 확인에서 규칙들을 판정해 낼 주문을 정한다 (docs/TRD.md 5·6장, REQUIREMENTS 6장).

주문을 내거나 진행 상태를 저장하지 않는다. 그 일은 runner/ 가 한다 (M6).
"""

import math
from dataclasses import dataclass, field, replace
from datetime import date
from fractions import Fraction
from typing import Literal

from krx_trade_scenario.strategy.conditions import JudgingData, Verdict, judge_condition
from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    Notify,
    RaiseStop,
    Rule,
    SellAdded,
    SellAll,
    SellPart,
    StopStrategy,
    Strategy,
)


@dataclass(frozen=True)
class Progress:
    """진행 상태: 실행된 규칙과 그 날, 누적 매수액(원), 보유 수량,
    진입 뒤 더 산 수량(증액분), 지금 손절 가격."""

    executed: dict[str, date]
    bought: int
    holding: int
    added: int
    stop_price: int


@dataclass(frozen=True)
class Order:
    """낼 주문. 시장가면 price 는 None."""

    rule: str
    side: Literal["buy", "sell"]
    quantity: int
    kind: Literal["limit", "market"]
    price: int | None


@dataclass(frozen=True)
class RuleOutcome:
    """규칙 하나의 결과. 판정 대상에서 빠졌으면 verdict 없이 note 에 이유가 있다.

    판정했으면 verdict 가 있고, 충족했는데 행동하지 않았으면 note 에 이유가 있다.
    """

    name: str
    verdict: Verdict | None
    note: str | None = None


@dataclass(frozen=True)
class CheckResult:
    rules: list[RuleOutcome]
    orders: list[Order] = field(default_factory=list)
    new_stop_price: int | None = None
    stop_reason: str | None = None
    notices: list[str] = field(default_factory=list)


def skip_reason(rule: Rule, data: JudgingData, progress: Progress) -> str | None:
    """판정 대상에서 빠지는 이유. 대상이면 None."""
    if rule.timing not in data.timings:
        return "other_timing"
    if rule.once and rule.name in progress.executed:
        return "already_ran"
    if rule.after and not any(name in progress.executed for name in rule.after):
        return "waits_for_after"
    if any(name in progress.executed for name in rule.blocked_by):
        return "blocked"
    return None


def combined_verdict(rule: Rule, data: JudgingData) -> Verdict:
    """하나라도 불충족이면 불충족, 그 밖에 하나라도 확인 못 함이면 확인 못 함 (첫 이유)."""
    verdicts: list[Verdict] = [judge_condition(c, data, rule.conditions) for c in rule.conditions]
    if any(v.outcome == "unmet" for v in verdicts):
        return Verdict("unmet")
    unknown: list[Verdict] = [v for v in verdicts if v.outcome == "unknown"]
    return unknown[0] if unknown else Verdict("met")


@dataclass
class Tally:
    """한 확인 안에서 쌓아 가는 결과. 매도는 남은 보유에서 뺀다."""

    remaining: int
    outcomes: list[RuleOutcome] = field(default_factory=list)
    buys: list[Order] = field(default_factory=list)
    sells: list[Order] = field(default_factory=list)
    new_stop_price: int | None = None
    stop_reason: str | None = None
    notices: list[str] = field(default_factory=list)


def buy_order(
    rule: Rule, action: BuyUpTo, data: JudgingData, progress: Progress, budget: int
) -> Order | str:
    """(투입 금액 × 누적 비중 − 누적 매수액) ÷ 현재가, 소수점 아래 버림. 못 내면 이유."""
    if data.price is None:
        return "no_price"
    shares: int = math.floor((Fraction(budget) * action.weight - progress.bought) / data.price)
    if shares <= 0:
        return "zero_shares"
    return Order(rule.name, "buy", shares, "limit", data.price)


def sell_quantity(action: SellAdded | SellPart | SellAll, tally: Tally, progress: Progress) -> int:
    if isinstance(action, SellAdded):
        return min(progress.added, tally.remaining)
    if isinstance(action, SellPart):
        return tally.remaining * action.percent // 100
    return tally.remaining


def sell_order(
    rule: Rule, action: SellAdded | SellPart | SellAll, tally: Tally, progress: Progress
) -> Order | str:
    """남은 보유에서 판다. 손절(가격 없는 전량 매도)은 시장가."""
    if tally.remaining <= 0:
        return "nothing_held"
    shares: int = sell_quantity(action, tally, progress)
    if shares <= 0:
        return "zero_shares"
    kind: Literal["limit", "market"] = "market" if action.price is None else "limit"
    return Order(rule.name, "sell", shares, kind, action.price)


def act_without_order(action: object, progress: Progress, tally: Tally) -> str | None:
    """손절선 변경(올리기만), 전략 중단, 알림."""
    if isinstance(action, RaiseStop):
        if action.price <= progress.stop_price:
            return "not_higher"
        tally.new_stop_price = action.price
    elif isinstance(action, StopStrategy):
        tally.stop_reason = action.reason
    elif isinstance(action, Notify):
        tally.notices.append(action.message)
    return None


def act(rule: Rule, data: JudgingData, progress: Progress, budget: int, tally: Tally) -> str | None:
    """충족한 규칙의 행동을 쌓는다. 하지 못했으면 그 이유."""
    action: object = rule.action
    if isinstance(action, BuyUpTo):
        made: Order | str = buy_order(rule, action, data, progress, budget)
        target: list[Order] = tally.buys
    elif isinstance(action, SellAdded | SellPart | SellAll):
        made = sell_order(rule, action, tally, progress)
        target = tally.sells
    else:
        return act_without_order(action, progress, tally)
    if isinstance(made, str):
        return made
    target.append(made)
    tally.remaining -= made.quantity if made.side == "sell" else 0
    return None


def outcome_for(
    rule: Rule, data: JudgingData, progress: Progress, budget: int, tally: Tally
) -> RuleOutcome:
    reason: str | None = skip_reason(rule, data, progress)
    if reason is not None:
        return RuleOutcome(rule.name, None, reason)
    verdict: Verdict = combined_verdict(rule, data)
    if verdict.outcome != "met":
        return RuleOutcome(rule.name, verdict)
    return RuleOutcome(rule.name, verdict, act(rule, data, progress, budget, tally))


def finish(strategy: Strategy, tally: Tally) -> CheckResult:
    """규칙 차례로 되돌리고, 매도가 있으면 매수는 내지 않는다 (같은 확인에서 매도 우선)."""
    place: dict[str, int] = {r.name: i for i, r in enumerate(strategy.rules)}
    outcomes: list[RuleOutcome] = sorted(tally.outcomes, key=lambda o: place[o.name])
    held_back: set[str] = {o.rule for o in tally.buys} if tally.sells else set()
    outcomes = [replace(o, note="sell_first") if o.name in held_back else o for o in outcomes]
    orders: list[Order] = sorted(tally.sells or tally.buys, key=lambda o: place[o.rule])
    return CheckResult(outcomes, orders, tally.new_stop_price, tally.stop_reason, tally.notices)


def judge_rules(
    strategy: Strategy, data: JudgingData, progress: Progress, budget: int
) -> CheckResult:
    """이번 확인의 결과. 손절 규칙을 먼저 판정해, 손절이 나가면 다른 매도는 남은 보유가 없다.

    실행된 규칙과 지금 손절 가격은 진행 상태의 값으로 판정한다 (판정 자료의 같은 칸을 덮는다).
    """
    data = replace(data, executed=progress.executed, stop_price=progress.stop_price)
    tally: Tally = Tally(remaining=progress.holding)
    for rule in sorted(strategy.rules, key=lambda r: r.role != "stop_loss"):
        tally.outcomes.append(outcome_for(rule, data, progress, budget, tally))
    return finish(strategy, tally)
