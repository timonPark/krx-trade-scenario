"""전략이 반드시 갖는 것의 검사 (REQUIREMENTS 6장). 어긋난 이유를 모두 돌려준다."""

from fractions import Fraction

from krx_trade_scenario.strategy.model import BuyUpTo, PriceRange, Rule, SellAll, Strategy

# 진입 가격이 현재가에서 벗어나도 되는 비율의 역수 (±10%).
NEAR_PRICE_DIVISOR: int = 10


def rules_of(strategy: Strategy, role: str) -> list[Rule]:
    return [rule for rule in strategy.rules if rule.role == role]


def count_problems(strategy: Strategy) -> list[str]:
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


def entry_range(strategy: Strategy) -> tuple[int, int] | None:
    """진입 규칙의 가격 범위 (아래, 위). 하나뿐인 진입 규칙에 범위 조건이 없으면 None."""
    entries: list[Rule] = rules_of(strategy, "entry")
    ranges: list[PriceRange] = [
        c for c in (entries[0].conditions if len(entries) == 1 else []) if isinstance(c, PriceRange)
    ]
    return (ranges[0].low, ranges[0].high) if ranges else None


def final_target_price(strategy: Strategy) -> int | None:
    finals: list[Rule] = rules_of(strategy, "final_target")
    action: object = finals[0].action if len(finals) == 1 else None
    return action.price if isinstance(action, SellAll) else None


def price_order_problems(strategy: Strategy) -> list[str]:
    span: tuple[int, int] | None = entry_range(strategy)
    final: int | None = final_target_price(strategy)
    problems: list[str] = []
    if span is None:
        problems.append("진입 규칙에 가격 범위 조건이 없다")
    if len(rules_of(strategy, "final_target")) == 1 and final is None:
        problems.append("최종 목표 규칙은 지정가로 전량 매도해야 한다")
    if span is not None and final is not None and not strategy.initial_stop < span[0] < final:
        problems.append(
            f"처음 손절 가격({strategy.initial_stop}) < 진입가({span[0]}) "
            f"< 최종 목표가({final}) 가 아니다"
        )
    return problems


def weight_problems(strategy: Strategy) -> list[str]:
    """진입 → 증액 차례로 누적 비중이 늘기만 하고 100% 이하."""
    buys: list[Rule] = rules_of(strategy, "entry") + rules_of(strategy, "add")
    weights: list[Fraction] = [r.action.weight for r in buys if isinstance(r.action, BuyUpTo)]
    problems: list[str] = []
    if len(weights) != len(buys):
        problems.append("진입·증액 규칙의 행동은 누적 비중까지 매수여야 한다")
    for before, after in zip(weights, weights[1:], strict=False):
        if after <= before:
            problems.append(f"누적 비중이 늘지 않는다: {before} → {after}")
    problems += [f"누적 비중이 100% 를 넘는다: {w}" for w in weights if w > 1]
    return problems + [f"누적 비중이 0 이하다: {w}" for w in weights if w <= 0]


def reference_problems(strategy: Strategy) -> list[str]:
    names: list[str] = [rule.name for rule in strategy.rules]
    problems: list[str] = [
        f"규칙 이름 '{n}' 이 겹친다" for n in sorted(set(names)) if names.count(n) > 1
    ]
    for rule in strategy.rules:
        problems += [
            f"'{rule.name}' 의 선행 규칙 '{n}' 이 없다" for n in rule.after if n not in names
        ]
        problems += [
            f"'{rule.name}' 의 막는 규칙 '{n}' 이 없다" for n in rule.blocked_by if n not in names
        ]
    return problems


def near_price_problems(strategy: Strategy, current_price: int) -> list[str]:
    """진입 범위의 두 끝이 현재가의 ±10% 안. 정확히 10% 는 안이다."""
    span: tuple[int, int] | None = entry_range(strategy)
    if span is None:
        return []
    far: bool = any(abs(p - current_price) * NEAR_PRICE_DIVISOR > current_price for p in span)
    message: str = f"진입 가격 {span[0]}~{span[1]} 이 현재가 {current_price} 의 ±10% 밖이다"
    return [message] if far else []


def strategy_problems(strategy: Strategy, current_price: int) -> list[str]:
    """반드시 갖는 것에 어긋난 이유들. 빈 목록이면 통과다. 기간(1 이상)은 모델이 검사한다."""
    return (
        count_problems(strategy)
        + price_order_problems(strategy)
        + weight_problems(strategy)
        + reference_problems(strategy)
        + near_price_problems(strategy, current_price)
    )
