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
    Action,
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


SELL_ROLES: frozenset[str] = frozenset({"stop_loss", "target", "final_target"})


@dataclass
class PendingCheck:
    """한 확인 안에서 쌓아 가는 결과.

    매도는 남은 보유에서 빼고, 매수는 이번 확인에서 정한 매수액을 누적 매수액에 더해 계산한다.
    sell_met 은 매도·손절 규칙이 충족했는지다 (주문이 0주라 생기지 않았어도).
    """

    remaining: int
    planned_buy: int = 0
    sell_met: bool = False
    outcomes: list[RuleOutcome] = field(default_factory=list)
    buys: list[Order] = field(default_factory=list)
    sells: list[Order] = field(default_factory=list)
    new_stop_price: int | None = None
    stop_reason: str | None = None
    notices: list[str] = field(default_factory=list)


def buy_order(
    rule: Rule, action: BuyUpTo, data: JudgingData, bought: int, committed_amount: int
) -> Order | str:
    """(투입 금액 × 누적 비중 − 누적 매수액) ÷ 현재가, 소수점 아래 버림. 못 내면 이유.

    bought 는 진행 상태의 누적 매수액에 이번 확인에서 이미 정한 매수액을 더한 값이다.
    """
    if data.price is None:
        return "no_price"
    gap: Fraction = Fraction(committed_amount) * action.weight - bought
    shares: int = math.floor(gap / data.price)
    if shares <= 0:
        return "zero_shares"
    return Order(rule.name, "buy", shares, "limit", data.price)


def sell_quantity(
    action: SellAdded | SellPart | SellAll, pending: PendingCheck, progress: Progress
) -> int:
    """증액분, 남은 보유의 X%(버림), 남은 보유 전부. 이번 확인에서 앞서 판 수량은 뺀 보유다."""
    if isinstance(action, SellAdded):
        return min(progress.added, pending.remaining)
    if isinstance(action, SellPart):
        return pending.remaining * action.percent // 100
    return pending.remaining


def sell_order(
    rule: Rule, action: SellAdded | SellPart | SellAll, pending: PendingCheck, progress: Progress
) -> Order | str:
    """남은 보유에서 판다. 손절(가격 없는 전량 매도)은 시장가."""
    if pending.remaining <= 0:
        return "nothing_held"
    shares: int = sell_quantity(action, pending, progress)
    if shares <= 0:
        return "zero_shares"
    kind: Literal["limit", "market"] = "market" if action.price is None else "limit"
    return Order(rule.name, "sell", shares, kind, action.price)


def record_non_order_action(
    action: RaiseStop | StopStrategy | Notify, progress: Progress, pending: PendingCheck
) -> str | None:
    """손절선 변경(지금 값과 이번 확인에서 이미 올린 값보다 높을 때만), 전략 중단, 알림."""
    if isinstance(action, RaiseStop):
        highest: int = max(progress.stop_price, pending.new_stop_price or 0)
        if action.price <= highest:
            return "not_higher"
        pending.new_stop_price = action.price
    elif isinstance(action, StopStrategy):
        pending.stop_reason = action.reason
    else:
        pending.notices.append(action.message)
    return None


def record_buy(
    rule: Rule,
    action: BuyUpTo,
    data: JudgingData,
    progress: Progress,
    committed_amount: int,
    pending: PendingCheck,
) -> str | None:
    bought: int = progress.bought + pending.planned_buy
    made: Order | str = buy_order(rule, action, data, bought, committed_amount)
    if isinstance(made, str):
        return made
    pending.buys.append(made)
    pending.planned_buy += made.quantity * (made.price or 0)
    return None


def record_sell(
    rule: Rule, action: SellAdded | SellPart | SellAll, progress: Progress, pending: PendingCheck
) -> str | None:
    made: Order | str = sell_order(rule, action, pending, progress)
    if isinstance(made, str):
        return made
    pending.sells.append(made)
    pending.remaining -= made.quantity
    return None


def apply_action(
    rule: Rule, data: JudgingData, progress: Progress, committed_amount: int, pending: PendingCheck
) -> str | None:
    """충족한 규칙의 행동을 쌓는다. 하지 못했으면 그 이유."""
    action: Action = rule.action
    if rule.role in SELL_ROLES:
        pending.sell_met = True
    if isinstance(action, BuyUpTo):
        return record_buy(rule, action, data, progress, committed_amount, pending)
    if isinstance(action, SellAdded | SellPart | SellAll):
        return record_sell(rule, action, progress, pending)
    return record_non_order_action(action, progress, pending)


def outcome_for(
    rule: Rule, data: JudgingData, progress: Progress, committed_amount: int, pending: PendingCheck
) -> RuleOutcome:
    reason: str | None = skip_reason(rule, data, progress)
    if reason is not None:
        return RuleOutcome(rule.name, None, reason)
    verdict: Verdict = combined_verdict(rule, data)
    if verdict.outcome != "met":
        return RuleOutcome(rule.name, verdict)
    note: str | None = apply_action(rule, data, progress, committed_amount, pending)
    return RuleOutcome(rule.name, verdict, note)


def build_check_result(strategy: Strategy, pending: PendingCheck) -> CheckResult:
    """규칙 차례로 되돌린다. 매도·손절이 충족했거나 전략을 중단하면 매수는 내지 않는다."""
    place: dict[str, int] = {r.name: i for i, r in enumerate(strategy.rules)}
    outcomes: list[RuleOutcome] = sorted(pending.outcomes, key=lambda o: place[o.name])
    hold: bool = pending.sell_met or pending.stop_reason is not None
    note: str = "sell_first" if pending.sell_met else "strategy_stops"
    held_back: set[str] = {o.rule for o in pending.buys} if hold else set()
    outcomes = [replace(o, note=note) if o.name in held_back else o for o in outcomes]
    orders: list[Order] = pending.sells + ([] if hold else pending.buys)
    orders.sort(key=lambda o: place[o.rule])
    return CheckResult(
        outcomes, orders, pending.new_stop_price, pending.stop_reason, pending.notices
    )


def judge_rules(
    strategy: Strategy, data: JudgingData, progress: Progress, committed_amount: int
) -> CheckResult:
    """이번 확인의 결과. 손절 규칙을 먼저 판정해, 손절이 나가면 다른 매도는 남은 보유가 없다.

    실행된 규칙과 지금 손절 가격은 진행 상태의 값으로 판정한다 (판정 자료의 같은 칸을 덮는다).
    """
    data = replace(data, executed=progress.executed, stop_price=progress.stop_price)
    pending: PendingCheck = PendingCheck(remaining=progress.holding)
    for rule in sorted(strategy.rules, key=lambda r: r.role != "stop_loss"):
        pending.outcomes.append(outcome_for(rule, data, progress, committed_amount, pending))
    return build_check_result(strategy, pending)
