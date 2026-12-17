"""전략이 반드시 갖는 것의 검사 (REQUIREMENTS 6장). 어긋난 이유를 모두 돌려준다."""

from fractions import Fraction

from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    Close,
    DaysSinceRule,
    Notify,
    Price,
    PriceRange,
    RaiseStop,
    Role,
    Rule,
    SellAdded,
    SellAll,
    SellPart,
    StopPrice,
    StopStrategy,
    Strategy,
)

# 진입 가격이 현재가에서 벗어나도 되는 비율의 역수 (±10%).
NEAR_PRICE_DIVISOR: int = 10
# 역할마다 쓸 수 있는 행동. 매수는 진입·증액만, 손절은 전량 매도만 한다.
ROLE_ACTIONS: dict[Role, tuple[type, ...]] = {
    "entry": (BuyUpTo,),
    "add": (BuyUpTo,),
    "stop_loss": (SellAll,),
    "target": (SellAdded, SellPart),
    "final_target": (SellAll,),
    "time_exit": (SellAll,),
    "raise_stop": (RaiseStop,),
    "notify": (Notify,),
    "stop_strategy": (StopStrategy,),
}


# 가격 없이(시장가) 전량을 팔아야 하는 역할과, 어긋났을 때 문구에 쓰는 주어.
MARKET_SELL_SUBJECTS: dict[Role, str] = {"stop_loss": "손절은", "time_exit": "기간 매도는"}


def rules_of(strategy: Strategy, role: Role) -> list[Rule]:
    return [each for each in strategy.rules if each.role == role]


def rule_count_problems(strategy: Strategy) -> list[str]:
    problems: list[str] = []
    entries: int = len(rules_of(strategy, "entry"))
    finals: int = len(rules_of(strategy, "final_target"))
    if entries != 1:
        problems.append(f"진입 규칙이 하나여야 한다 ({entries}개)")
    if not rules_of(strategy, "stop_loss"):
        problems.append("손절 규칙이 없다")
    if finals != 1:
        problems.append(f"최종 목표 규칙이 하나여야 한다 ({finals}개)")
    return problems


def action_problems(strategy: Strategy) -> list[str]:
    """역할에 맞지 않는 행동. 손절은 시장가(가격 없는 전량 매도)여야 한다."""
    problems: list[str] = []
    for each in strategy.rules:
        if not isinstance(each.action, ROLE_ACTIONS[each.role]):
            problems.append(
                f"'{each.name}' 의 행동 {each.action.kind} 은 {each.role} 에 맞지 않는다"
            )
        elif (
            each.role in MARKET_SELL_SUBJECTS
            and isinstance(each.action, SellAll)
            and each.action.price
        ):
            problems.append(f"'{each.name}' {MARKET_SELL_SUBJECTS[each.role]} 시장가여야 한다")
    return problems


def period_exit_problems(strategy: Strategy) -> list[str]:
    """기간 매도는 진입 규칙 뒤 거래일 조건을 갖고, 그 거래일 수는 전략의 기간과 같다."""
    entries: list[str] = [each.name for each in rules_of(strategy, "entry")]
    problems: list[str] = []
    for each in rules_of(strategy, "time_exit"):
        counts: list[DaysSinceRule] = [
            condition
            for condition in each.conditions
            if isinstance(condition, DaysSinceRule) and condition.rule in entries
        ]
        if not counts:
            problems.append(f"'{each.name}' 에 진입 뒤 거래일 조건이 없다")
        problems += [
            f"'{each.name}' 의 거래일 수 {count.days} 이 기간 {strategy.period_days} 과 다르다"
            for count in counts
            if count.days != strategy.period_days
        ]
    return problems


def stop_condition_problems(strategy: Strategy) -> list[str]:
    """손절 규칙의 가격·종가 조건은 고정 가격이 아니라 지금 손절 가격을 가리킨다."""
    return [
        f"'{each.name}' 의 손절 조건은 지금 손절 가격을 가리켜야 한다"
        for each in rules_of(strategy, "stop_loss")
        if any(
            isinstance(c, Price | Close) and not isinstance(c.target, StopPrice)
            for c in each.conditions
        )
    ]


def entry_range(strategy: Strategy) -> PriceRange | None:
    """하나뿐인 진입 규칙의 하나뿐인 가격 범위. 그렇지 않으면 None."""
    entries: list[Rule] = rules_of(strategy, "entry")
    ranges: list[PriceRange] = [
        c for c in (entries[0].conditions if len(entries) == 1 else []) if isinstance(c, PriceRange)
    ]
    return ranges[0] if len(ranges) == 1 else None


def final_target_price(strategy: Strategy) -> int | None:
    finals: list[Rule] = rules_of(strategy, "final_target")
    action: object = finals[0].action if len(finals) == 1 else None
    return action.price if isinstance(action, SellAll) else None


def price_order_problems(strategy: Strategy) -> list[str]:
    """처음 손절 가격 < 진입 범위(두 끝 모두) < 최종 목표가."""
    span: PriceRange | None = entry_range(strategy)
    final: int | None = final_target_price(strategy)
    problems: list[str] = []
    if span is None:
        problems.append("진입 규칙에는 가격 범위 조건이 하나여야 한다")
    if len(rules_of(strategy, "final_target")) == 1 and final is None:
        problems.append("최종 목표 규칙은 지정가로 전량 매도해야 한다")
    if (
        span is not None
        and final is not None
        and not strategy.initial_stop < span.low <= span.high < final
    ):
        problems.append(
            f"처음 손절 가격({strategy.initial_stop}) < 진입 범위({span.low}~{span.high}) "
            f"< 최종 목표가({final}) 가 아니다"
        )
    return problems


def raise_stop_problems(strategy: Strategy) -> list[str]:
    """올린 손절 가격은 처음 손절 가격보다 높고 최종 목표가보다 낮다."""
    final: int | None = final_target_price(strategy)
    return [
        f"'{each.name}' 의 손절 가격 {each.action.price} 이 "
        "처음 손절 가격과 최종 목표가 사이가 아니다"
        for each in rules_of(strategy, "raise_stop")
        if isinstance(each.action, RaiseStop)
        and final is not None
        and not strategy.initial_stop < each.action.price < final
    ]


def weight_problems(strategy: Strategy) -> list[str]:
    """진입 → 증액 차례로 누적 비중이 늘기만 하고 100% 이하."""
    buys: list[Rule] = rules_of(strategy, "entry") + rules_of(strategy, "add")
    weights: list[Fraction] = [r.action.weight for r in buys if isinstance(r.action, BuyUpTo)]
    problems: list[str] = []
    for before, after in zip(weights, weights[1:], strict=False):
        if after <= before:
            problems.append(f"누적 비중이 늘지 않는다: {before} → {after}")
    problems += [f"누적 비중이 100% 를 넘는다: {w}" for w in weights if w > 1]
    return problems + [f"누적 비중이 0 이하다: {w}" for w in weights if w <= 0]


def referenced_names(each: Rule) -> list[tuple[str, str]]:
    """규칙이 가리키는 다른 규칙 이름과 그 자리."""
    in_conditions: list[str] = [c.rule for c in each.conditions if isinstance(c, DaysSinceRule)]
    return (
        [("선행 규칙", n) for n in each.after]
        + [("막는 규칙", n) for n in each.blocked_by]
        + [("조건의 규칙", n) for n in in_conditions]
    )


def reference_problems(strategy: Strategy) -> list[str]:
    names: list[str] = [each.name for each in strategy.rules]
    problems: list[str] = [
        f"규칙 이름 '{n}' 이 겹친다" for n in sorted(set(names)) if names.count(n) > 1
    ]
    for each in strategy.rules:
        for place, name in referenced_names(each):
            if name not in names:
                problems.append(f"'{each.name}' 의 {place} '{name}' 이 없다")
            elif name == each.name:
                problems.append(f"'{each.name}' 의 {place} 가 자기 자신이다")
    return problems


def near_price_problems(strategy: Strategy, current_price: int) -> list[str]:
    """진입 범위의 두 끝이 현재가의 ±10% 안. 정확히 10% 는 안이다."""
    span: PriceRange | None = entry_range(strategy)
    if span is None:
        return []
    ends: tuple[int, int] = (span.low, span.high)
    far: bool = any(abs(p - current_price) * NEAR_PRICE_DIVISOR > current_price for p in ends)
    message: str = f"진입 가격 {span.low}~{span.high} 이 현재가 {current_price} 의 ±10% 밖이다"
    return [message] if far else []


def strategy_problems(strategy: Strategy, current_price: int) -> list[str]:
    """반드시 갖는 것에 어긋난 이유들. 빈 목록이면 통과다. 기간(1 이상)은 모델이 검사한다."""
    return (
        rule_count_problems(strategy)
        + action_problems(strategy)
        + stop_condition_problems(strategy)
        + period_exit_problems(strategy)
        + price_order_problems(strategy)
        + raise_stop_problems(strategy)
        + weight_problems(strategy)
        + reference_problems(strategy)
        + near_price_problems(strategy, current_price)
    )
