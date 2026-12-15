"""규칙 판정과 낼 주문 (#105). 예시 전략 본보기에 값을 넣어 본다."""

from dataclasses import replace
from datetime import date

from krx_trade_scenario.strategy.conditions import JudgingData, Verdict
from krx_trade_scenario.strategy.judge import CheckResult, Order, Progress, judge_rules
from krx_trade_scenario.strategy.model import (
    Condition,
    Price,
    PriceRange,
    Rule,
    SellAll,
    StopPrice,
    StopStrategy,
    Strategy,
    Timing,
)
from tests.strategy_examples import (
    ADD_BREAKOUT,
    ADD_SETTLED,
    ENTRY,
    FINAL_TARGET,
    FIRST_TARGET,
    example_strategy,
    rule,
)
from tests.test_strategy_conditions import BASE

TODAY: date = BASE.today
BUDGET: int = 3_000_000
START: Progress = Progress(executed={}, bought=0, holding=0, added=0, stop_price=201_500)
# 진입 4주(206,000원)와 증액분 6주를 산 뒤.
HOLDING: Progress = Progress(
    executed={ENTRY: date(2026, 12, 2), ADD_BREAKOUT: date(2026, 12, 8)},
    bought=2_124_000,
    holding=10,
    added=6,
    stop_price=201_500,
)


def at(*timings: Timing, **changes: object) -> JudgingData:
    return replace(BASE, timings=frozenset(timings), **changes)


def check(data: JudgingData, progress: Progress = START, budget: int = BUDGET) -> CheckResult:
    return judge_rules(example_strategy(), data, progress, budget)


def outcome_of(result: CheckResult, name: str) -> str:
    return next(r.note or r.verdict.outcome for r in result.rules if r.name == name)


def test_entry_buys_a_third_of_the_budget() -> None:
    """1,000,000원 ÷ 206,000원 = 4.85 → 4주."""
    result: CheckResult = check(at("intraday", price=206_000))
    assert result.orders == [Order(ENTRY, "buy", 4, "limit", 206_000)]


def test_entry_too_small_for_one_share_orders_nothing() -> None:
    result: CheckResult = check(at("intraday", price=206_000), budget=500_000)
    assert result.orders == []
    assert outcome_of(result, ENTRY) == "zero_shares"


def test_add_waits_for_the_entry() -> None:
    breakout: JudgingData = at("close", price=216_000, close=216_000, volume=1_000_000)
    assert outcome_of(check(breakout), ADD_BREAKOUT) == "waits_for_after"
    added: CheckResult = check(breakout, replace(START, executed={ENTRY: TODAY}, bought=824_000))
    assert added.orders == [Order(ADD_BREAKOUT, "buy", 6, "limit", 216_000)]


def test_raising_the_stop_follows_either_add() -> None:
    settled_only: Progress = replace(HOLDING, executed={ENTRY: TODAY, ADD_SETTLED: TODAY})
    result: CheckResult = check(at("intraday", price=210_000), settled_only)
    assert result.new_stop_price == 205_000


def test_adds_stop_after_the_first_target() -> None:
    sold: Progress = replace(HOLDING, executed={**HOLDING.executed, FIRST_TARGET: TODAY})
    breakout: JudgingData = at("close", price=216_000, close=216_000, volume=1_000_000)
    assert outcome_of(check(breakout, sold), ADD_SETTLED) == "blocked"
    assert all(o.side != "buy" for o in check(breakout, sold).orders)


def test_once_rules_do_not_run_twice() -> None:
    result: CheckResult = check(
        at("intraday", price=206_000), replace(START, executed={ENTRY: TODAY})
    )
    assert result.orders == []
    assert outcome_of(result, ENTRY) == "already_ran"


def test_stop_wins_over_a_buy_in_the_same_check() -> None:
    """15:19 확인: 진입(장중)과 종가 손절(장 마감)이 함께 맞으면 손절만."""
    data: JudgingData = at("intraday", "close", price=206_000, close=206_000)
    holding_little: Progress = replace(START, holding=2, stop_price=207_000)
    result: CheckResult = check(data, holding_little)
    assert result.orders == [Order("손절 종가", "sell", 2, "market", None)]
    assert outcome_of(result, ENTRY) == "sell_first"


def test_two_stops_in_one_check_sell_once() -> None:
    emergency: list[Condition] = [Price(op="lte", target=StopPrice(minus=3_000))]
    strategy: Strategy = example_strategy()
    extra: Rule = rule("장중 비상 손절", "stop_loss", "intraday", emergency, SellAll(), once=False)
    with_emergency: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, extra]})
    data: JudgingData = at("intraday", "close", price=198_000, close=198_000)
    result: CheckResult = judge_rules(with_emergency, data, HOLDING, BUDGET)
    assert result.orders == [Order("손절 종가", "sell", 10, "market", None)]


def test_first_target_sells_only_the_added_shares() -> None:
    result: CheckResult = check(at("intraday", price=224_000), HOLDING)
    assert result.orders == [Order(FIRST_TARGET, "sell", 6, "limit", 224_000)]


def test_targets_reached_together_never_sell_more_than_held() -> None:
    result: CheckResult = check(at("intraday", price=233_000), HOLDING)
    sold: list[tuple[str, int]] = [(o.rule, o.quantity) for o in result.orders]
    assert sold == [(FIRST_TARGET, 6), ("2차 목표 226,000원", 2), (FINAL_TARGET, 2)]


def test_raising_the_stop_never_lowers_it() -> None:
    high_stop: Progress = replace(HOLDING, stop_price=206_000)
    result: CheckResult = check(at("intraday", price=210_000), high_stop)
    assert result.new_stop_price is None
    assert outcome_of(result, "손절선 상향") == "not_higher"


def test_stopping_the_strategy_gives_a_reason() -> None:
    deadline: Rule = rule(
        "진입 기한", "stop_strategy", "close", [], StopStrategy(reason="진입 기한")
    )
    strategy: Strategy = example_strategy()
    with_deadline: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, deadline]})
    result: CheckResult = judge_rules(with_deadline, at("close", close=210_000), START, BUDGET)
    assert result.stop_reason == "진입 기한"
    assert result.orders == []


def test_unknown_condition_means_no_action() -> None:
    result: CheckResult = check(at("intraday", price=None))
    assert result.orders == []
    entry_verdict: Verdict = next(r.verdict for r in result.rules if r.name == ENTRY)
    assert entry_verdict.outcome == "unknown"


def test_only_rules_of_this_check_timing_are_judged() -> None:
    result: CheckResult = check(at("daily", price=206_000))
    assert outcome_of(result, ENTRY) == "other_timing"
    assert result.orders == []


def test_selling_with_nothing_held_orders_nothing() -> None:
    result: CheckResult = check(at("close", close=201_000), START)
    assert result.orders == []
    assert outcome_of(result, "손절 종가") == "nothing_held"


def test_notify_rules_give_notices() -> None:
    sell_streak_known: JudgingData = at("close", close=215_000)
    result: CheckResult = check(sell_streak_known, HOLDING)
    assert "청산 검토 박스 재진입" in result.notices


def test_same_input_gives_the_same_result() -> None:
    data: JudgingData = at("intraday", "close", price=233_000, close=233_000)
    assert check(data, HOLDING) == check(data, HOLDING)


def test_entry_range_condition_is_used_as_written() -> None:
    narrow: list[Condition] = [PriceRange(low=206_000, high=206_000)]
    strategy: Strategy = example_strategy()
    rules: list[Rule] = [
        r.model_copy(update={"conditions": narrow}) if r.name == ENTRY else r
        for r in strategy.rules
    ]
    changed: Strategy = strategy.model_copy(update={"rules": rules})
    assert judge_rules(changed, at("intraday", price=206_001), START, BUDGET).orders == []
