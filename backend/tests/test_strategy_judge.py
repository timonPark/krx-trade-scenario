"""규칙 판정과 낼 주문 (#105). 예시 전략 본보기에 값을 넣어 본다."""

from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.strategy.conditions import MarketData, Verdict
from krx_trade_scenario.strategy.judge import CheckResult, Order, Progress, judge_rules
from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    Condition,
    Price,
    PriceRange,
    RaiseStop,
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
from tests.test_strategy_conditions import APPROVED_ON, BASE
from tests.test_strategy_conditions import breakout_candles as conditions_breakout_candles

TODAY: date = BASE.today
COMMITTED_AMOUNT: int = 3_000_000
START: Progress = Progress(
    executed={},
    bought=0,
    holding=0,
    added=0,
    stop_price=201_500,
    approved_on=APPROVED_ON,
    days_since_approval=10,
)
# 진입 4주(206,000원)와 증액분 6주를 산 뒤.
HOLDING: Progress = Progress(
    executed={ENTRY: date(2026, 12, 2), ADD_BREAKOUT: date(2026, 12, 8)},
    bought=2_124_000,
    holding=10,
    added=6,
    stop_price=201_500,
    approved_on=APPROVED_ON,
    days_since_approval=10,
)


def at(*timings: Timing, **changes: object) -> MarketData:
    return replace(BASE, timings=frozenset(timings), **changes)


def check(
    data: MarketData, progress: Progress = START, committed_amount: int = COMMITTED_AMOUNT
) -> CheckResult:
    return judge_rules(example_strategy(), data, progress, committed_amount)


def outcome_of(result: CheckResult, name: str) -> str:
    return next(r.note or r.verdict.outcome for r in result.rules if r.name == name)


def test_entry_buys_a_third_of_the_committed_amount() -> None:
    """1,000,000원 ÷ 206,000원 = 4.85 → 4주."""
    result: CheckResult = check(at("intraday", price=206_000))
    assert result.orders == [Order(ENTRY, "buy", 4, "limit", 206_000)]


def test_entry_too_small_for_one_share_orders_nothing() -> None:
    result: CheckResult = check(at("intraday", price=206_000), committed_amount=500_000)
    assert result.orders == []
    assert outcome_of(result, ENTRY) == "zero_shares"


def test_add_waits_for_the_entry() -> None:
    breakout: MarketData = at("close", price=216_000, close=216_000, volume=1_000_000)
    assert outcome_of(check(breakout), ADD_BREAKOUT) == "waits_for_after"
    added: CheckResult = check(breakout, replace(START, executed={ENTRY: TODAY}, bought=824_000))
    assert added.orders == [Order(ADD_BREAKOUT, "buy", 6, "limit", 216_000)]


def test_raising_the_stop_follows_either_add() -> None:
    settled_only: Progress = replace(HOLDING, executed={ENTRY: TODAY, ADD_SETTLED: TODAY})
    result: CheckResult = check(at("intraday", price=210_000), settled_only)
    assert result.new_stop_price == 205_000
    assert result.orders == []
    before_adds: Progress = replace(HOLDING, executed={ENTRY: TODAY})
    waiting: CheckResult = check(at("intraday", price=210_000), before_adds)
    assert outcome_of(waiting, "손절선 상향") == "waits_for_after"


def test_adds_stop_after_the_first_target() -> None:
    """증액 216,000원 돌파의 조건이 맞아도 1차 목표가 실행됐으면 막는다."""
    after_target: Progress = replace(START, executed={ENTRY: TODAY, FIRST_TARGET: TODAY}, holding=4)
    breakout: MarketData = at("close", price=216_000, close=216_000, volume=1_000_000)
    result: CheckResult = check(breakout, after_target)
    assert outcome_of(result, ADD_BREAKOUT) == "blocked"
    assert result.orders == []


def test_once_rules_do_not_run_twice() -> None:
    result: CheckResult = check(
        at("intraday", price=206_000), replace(START, executed={ENTRY: TODAY})
    )
    assert result.orders == []
    assert outcome_of(result, ENTRY) == "already_ran"


def test_stop_wins_over_a_buy_in_the_same_check() -> None:
    """15:19 확인: 진입(장중)과 종가 손절(장 마감)이 함께 맞으면 손절만."""
    data: MarketData = at("intraday", "close", price=206_000, close=206_000)
    holding_little: Progress = replace(START, holding=2, stop_price=207_000)
    result: CheckResult = check(data, holding_little)
    assert result.orders == [Order("손절 종가", "sell", 2, "market", None)]
    assert outcome_of(result, ENTRY) == "sell_first"


def test_two_stops_in_one_check_sell_once() -> None:
    emergency: list[Condition] = [Price(op="lte", target=StopPrice(minus=3_000))]
    strategy: Strategy = example_strategy()
    extra: Rule = rule("장중 비상 손절", "stop_loss", "intraday", emergency, SellAll(), once=False)
    with_emergency: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, extra]})
    data: MarketData = at("intraday", "close", price=198_000, close=198_000)
    result: CheckResult = judge_rules(with_emergency, data, HOLDING, COMMITTED_AMOUNT)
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
    result: CheckResult = judge_rules(
        with_deadline, at("close", close=210_000), START, COMMITTED_AMOUNT
    )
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
    sell_streak_known: MarketData = at("close", close=215_000)
    result: CheckResult = check(sell_streak_known, HOLDING)
    assert "청산 검토 박스 재진입" in result.notices


def test_same_input_gives_the_same_result() -> None:
    data: MarketData = at("intraday", "close", price=233_000, close=233_000)
    assert check(data, HOLDING) == check(data, HOLDING)


def test_entry_range_condition_is_used_as_written() -> None:
    narrow: list[Condition] = [PriceRange(low=206_000, high=206_000)]
    strategy: Strategy = example_strategy()
    rules: list[Rule] = [
        r.model_copy(update={"conditions": narrow}) if r.name == ENTRY else r
        for r in strategy.rules
    ]
    changed: Strategy = strategy.model_copy(update={"rules": rules})
    assert judge_rules(changed, at("intraday", price=206_001), START, COMMITTED_AMOUNT).orders == []


def test_two_adds_in_one_check_never_buy_past_the_committed_amount() -> None:
    """75% 증액 6주(1,296,000원) 뒤 100% 증액은 남은 880,000원 ÷ 216,000원 = 4주."""
    entered: Progress = replace(START, executed={ENTRY: date(2026, 12, 9)}, bought=824_000)
    days: list[TossCandle] = breakout_days()
    data: MarketData = at("close", price=216_000, close=216_000, volume=1_000_000, candles=days)
    result: CheckResult = check(data, entered)
    bought: list[tuple[str, int]] = [(o.rule, o.quantity) for o in result.orders]
    assert bought == [(ADD_BREAKOUT, 6), (ADD_SETTLED, 4)]
    assert 824_000 + sum(o.quantity * (o.price or 0) for o in result.orders) <= COMMITTED_AMOUNT


def test_a_met_sell_without_shares_still_holds_back_buys() -> None:
    """증액 전(증액분 0)에 1차 목표와 증액이 함께 맞아도 매수는 나가지 않는다."""
    entered: Progress = replace(START, executed={ENTRY: TODAY}, bought=824_000, holding=4)
    data: MarketData = at("intraday", "close", price=224_000, close=224_000, volume=1_000_000)
    result: CheckResult = check(data, entered)
    assert result.orders == []
    assert outcome_of(result, FIRST_TARGET) == "zero_shares"
    assert outcome_of(result, ADD_BREAKOUT) == "sell_first"


def test_selling_half_of_one_share_orders_nothing() -> None:
    sold_first: dict[str, date] = {**HOLDING.executed, FIRST_TARGET: TODAY}
    one_left: Progress = replace(HOLDING, executed=sold_first, holding=1, added=0)
    result: CheckResult = check(at("intraday", price=226_000), one_left)
    assert result.orders == []
    assert outcome_of(result, "2차 목표 226,000원") == "zero_shares"


def test_buy_without_a_current_price_orders_nothing() -> None:
    entered: Progress = replace(START, executed={ENTRY: TODAY}, bought=824_000)
    data: MarketData = at("close", price=None, close=216_000, volume=1_000_000)
    assert outcome_of(check(data, entered), ADD_BREAKOUT) == "no_price"


def test_unmet_beats_unknown_and_unknown_beats_met() -> None:
    entered: Progress = replace(START, executed={ENTRY: TODAY}, bought=824_000)
    low_close_no_volume: MarketData = at("close", close=215_000, volume=None)
    high_close_no_volume: MarketData = at("close", close=216_000, volume=None)
    unmet: Verdict | None = verdict_of(check(low_close_no_volume, entered), ADD_BREAKOUT)
    unknown: Verdict | None = verdict_of(check(high_close_no_volume, entered), ADD_BREAKOUT)
    assert unmet is not None and unmet.outcome == "unmet"
    assert unknown is not None and unknown.outcome == "unknown"
    assert check(high_close_no_volume, entered).orders == []


def test_a_second_raise_in_one_check_cannot_lower_the_stop() -> None:
    lower: Rule = rule("손절선 낮게", "raise_stop", "intraday", [], RaiseStop(price=203_000))
    strategy: Strategy = example_strategy()
    both: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, lower]})
    result: CheckResult = judge_rules(
        both, at("intraday", price=210_000), HOLDING, COMMITTED_AMOUNT
    )
    assert result.new_stop_price == 205_000
    assert next(r.note for r in result.rules if r.name == "손절선 낮게") == "not_higher"


def test_raise_to_the_same_price_is_not_higher() -> None:
    same: Progress = replace(HOLDING, stop_price=205_000)
    assert outcome_of(check(at("intraday", price=210_000), same), "손절선 상향") == "not_higher"


def test_stop_loss_runs_again_after_it_ran() -> None:
    ran_before: Progress = replace(HOLDING, executed={**HOLDING.executed, "손절 종가": TODAY})
    result: CheckResult = check(at("close", close=201_000), ran_before)
    assert result.orders == [Order("손절 종가", "sell", 10, "market", None)]


def test_stopping_the_strategy_holds_back_buys() -> None:
    deadline: Rule = rule("진입 기한", "stop_strategy", "intraday", [], StopStrategy(reason="기한"))
    strategy: Strategy = example_strategy()
    both: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, deadline]})
    result: CheckResult = judge_rules(both, at("intraday", price=206_000), START, COMMITTED_AMOUNT)
    assert result.orders == []
    assert next(r.note for r in result.rules if r.name == ENTRY) == "strategy_stops"


def verdict_of(result: CheckResult, name: str) -> Verdict | None:
    return next(r.verdict for r in result.rules if r.name == name)


def breakout_days() -> list[TossCandle]:
    """3거래일 안착(돌파일 RSI 76.8)의 일봉: 증액 둘이 같은 15:19 확인에서 함께 맞는다."""
    return conditions_breakout_candles(768, 232, 1)


def test_stop_is_judged_before_targets_listed_earlier() -> None:
    """목표 규칙이 손절보다 앞에 적혀 있어도 손절이 먼저다: 손절 전량 하나만 나간다."""
    strategy: Strategy = example_strategy()
    targets_first: list[Rule] = sorted(strategy.rules, key=lambda r: r.role != "target")
    reordered: Strategy = strategy.model_copy(update={"rules": targets_first})
    raised: Progress = replace(HOLDING, stop_price=225_000)
    data: MarketData = at("open", "intraday", price=224_500)
    result: CheckResult = judge_rules(reordered, data, raised, COMMITTED_AMOUNT)
    assert result.orders == [Order("손절 시가", "sell", 10, "market", None)]


def test_example_foreign_selling_review_gives_a_notice() -> None:
    """예시 7번: 외국인 3거래일 연속 순매도면 청산 검토 알림 (주문 없음)."""
    first: date = TODAY - timedelta(days=3)
    selling: list[Flow] = [Flow(first + timedelta(days=i), -1_000, 0) for i in range(3)]
    result: CheckResult = check(at("daily", flows=selling), HOLDING)
    assert "청산 검토 외국인 순매도" in result.notices
    assert result.orders == []


def test_the_stop_price_comes_from_the_progress() -> None:
    data: MarketData = at("close", close=205_000)
    below_old_stop: list[str] = [o.rule for o in check(data, HOLDING).orders]
    raised: Progress = replace(HOLDING, stop_price=206_000)
    below_new_stop: list[str] = [o.rule for o in check(data, raised).orders]
    assert "손절 종가" not in below_old_stop
    assert "손절 종가" in below_new_stop


def test_a_period_exit_holds_back_a_buy_in_the_same_check() -> None:
    period: Rule = rule("기간 매도", "time_exit", "intraday", [], SellAll())
    more: Rule = rule(
        "장중 증액", "add", "intraday", [], BuyUpTo(weight=Fraction(1)), after=[ENTRY]
    )
    strategy: Strategy = example_strategy()
    both: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, period, more]})
    result: CheckResult = judge_rules(
        both, at("intraday", price=210_000), HOLDING, COMMITTED_AMOUNT
    )
    assert result.orders == [Order("기간 매도", "sell", 10, "market", None)]
    assert outcome_of(result, "장중 증액") == "sell_first"
