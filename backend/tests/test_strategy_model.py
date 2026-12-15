"""전략 모델과 반드시 갖는 것의 검증 (#100). 예시 전략 본보기는 tests/strategy_examples.py."""

from fractions import Fraction

import pytest
from pydantic import ValidationError

from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    CloseStreak,
    DaysSinceRule,
    FinancialVsYearAgo,
    Notify,
    Price,
    PriceRange,
    Rule,
    SellAll,
    StopPrice,
    StopStrategy,
    Strategy,
)
from krx_trade_scenario.strategy.validation import strategy_problems
from tests.strategy_examples import ADD_BREAKOUT, ENTRY, example_strategy, rule

CURRENT_PRICE: int = 206_000


def without_role(strategy: Strategy, role: str) -> Strategy:
    rules: list[Rule] = [rule for rule in strategy.rules if rule.role != role]
    return strategy.model_copy(update={"rules": rules})


def with_rule(strategy: Strategy, name: str, **changes: object) -> Strategy:
    rules: list[Rule] = [
        rule.model_copy(update=changes) if rule.name == name else rule for rule in strategy.rules
    ]
    return strategy.model_copy(update={"rules": rules})


def with_entry_range(low: int, high: int) -> Strategy:
    """진입 범위만 바꾼 본보기. 처음 손절 가격은 범위 아래로 둔다."""
    changed: Strategy = with_rule(
        example_strategy(), ENTRY, conditions=[PriceRange(low=low, high=high)]
    )
    return changed.model_copy(update={"initial_stop": low - 1_000})


def test_example_strategy_passes() -> None:
    assert strategy_problems(example_strategy(), CURRENT_PRICE) == []


def test_example_strategy_holds_the_thirteen_lines_as_sixteen_rules() -> None:
    """전제는 알림 둘, 2 손절은 종가·시가, 5 2차 목표는 두 단계, 7 청산 검토는 넷이 된다.

    150% 금지는 규칙이 아니라 누적 비중의 상한(100%)이다.
    """
    names: list[str] = [rule.name for rule in example_strategy().rules]
    assert len(names) == len(set(names)) == 16


def test_without_an_entry_is_refused() -> None:
    problems: list[str] = strategy_problems(
        without_role(example_strategy(), "entry"), CURRENT_PRICE
    )
    assert "진입 규칙이 하나여야 한다 (0개)" in problems


def test_two_entries_are_refused() -> None:
    strategy: Strategy = example_strategy()
    second: Rule = strategy.rules[2].model_copy(update={"name": "진입 둘"})
    doubled: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, second]})
    assert "진입 규칙이 하나여야 한다 (2개)" in strategy_problems(doubled, CURRENT_PRICE)


def test_without_a_stop_loss_is_refused() -> None:
    problems: list[str] = strategy_problems(
        without_role(example_strategy(), "stop_loss"), CURRENT_PRICE
    )
    assert "손절 규칙이 없다" in problems


def test_without_a_final_target_is_refused() -> None:
    problems: list[str] = strategy_problems(
        without_role(example_strategy(), "final_target"), CURRENT_PRICE
    )
    assert "최종 목표 규칙이 하나여야 한다 (0개)" in problems


def test_final_target_must_sell_everything_at_a_price() -> None:
    market: Strategy = with_rule(example_strategy(), "2차 목표 233,000원", action=SellAll())
    assert "최종 목표 규칙은 지정가로 전량 매도해야 한다" in strategy_problems(
        market, CURRENT_PRICE
    )


def test_without_a_period_cannot_be_made() -> None:
    data: dict[str, object] = example_strategy().model_dump()
    with pytest.raises(ValidationError):
        Strategy.model_validate({**data, "period_days": 0})
    del data["period_days"]
    with pytest.raises(ValidationError):
        Strategy.model_validate(data)


def test_stop_not_below_entry_is_refused() -> None:
    strategy: Strategy = example_strategy().model_copy(update={"initial_stop": 205_000})
    problems: list[str] = strategy_problems(strategy, CURRENT_PRICE)
    assert "처음 손절 가격(205000) < 진입가(205000) < 최종 목표가(233000) 가 아니다" in problems


def test_entry_not_below_final_target_is_refused() -> None:
    final: str = "2차 목표 233,000원"
    low_target: list[Price] = [Price(op="gte", target=205_000)]
    strategy: Strategy = with_rule(
        example_strategy(), final, conditions=low_target, action=SellAll(price=205_000)
    )
    problems: list[str] = strategy_problems(strategy, CURRENT_PRICE)
    assert "처음 손절 가격(201500) < 진입가(205000) < 최종 목표가(205000) 가 아니다" in problems


def test_weights_that_shrink_are_refused() -> None:
    strategy: Strategy = with_rule(
        example_strategy(), ADD_BREAKOUT, action=BuyUpTo(weight=Fraction(1, 4))
    )
    assert "누적 비중이 늘지 않는다: 1/3 → 1/4" in strategy_problems(strategy, CURRENT_PRICE)


def test_weights_over_all_are_refused() -> None:
    strategy: Strategy = with_rule(
        example_strategy(), ADD_BREAKOUT, action=BuyUpTo(weight=Fraction(3, 2))
    )
    assert "누적 비중이 100% 를 넘는다: 3/2" in strategy_problems(strategy, CURRENT_PRICE)


def test_unknown_rule_names_are_refused() -> None:
    strategy: Strategy = with_rule(
        example_strategy(), ADD_BREAKOUT, after=["없는 규칙"], blocked_by=["또 없는 규칙"]
    )
    problems: list[str] = strategy_problems(strategy, CURRENT_PRICE)
    assert f"'{ADD_BREAKOUT}' 의 선행 규칙 '없는 규칙' 이 없다" in problems
    assert f"'{ADD_BREAKOUT}' 의 막는 규칙 '또 없는 규칙' 이 없다" in problems


def test_entry_far_from_the_current_price_is_refused() -> None:
    message: str = "진입 가격 205000~208000 이 현재가 186000 의 ±10% 밖이다"
    assert message in strategy_problems(example_strategy(), 186_000)


def test_entry_exactly_ten_percent_away_passes() -> None:
    strategy: Strategy = with_entry_range(180_000, 200_000)
    assert strategy_problems(strategy, 200_000) == []
    assert strategy_problems(strategy, 200_010) == [
        "진입 가격 180000~200000 이 현재가 200010 의 ±10% 밖이다"
    ]


def test_basis_conditions_and_actions_can_be_written() -> None:
    """기본 안 2판이 쓰는 조건·행동 다섯 가지를 담고 JSON 으로 오가도 같다."""
    emergency = Price(op="lte", target=StopPrice(minus=3_000))
    above_high = CloseStreak(op="gt", price=216_000, days=3)
    earnings = FinancialVsYearAgo(item="operating_income", op="gte")
    since_entry = DaysSinceRule(rule=ENTRY, days=20)
    rules: list[Rule] = [
        rule("장중 비상 손절", "stop_loss", "intraday", [emergency], SellAll(), once=False),
        rule("증액 100%", "add", "close", [above_high], BuyUpTo(weight=Fraction(1))),
        rule("실적 알림", "notify", "daily", [earnings], Notify(message="실적")),
        rule("기간 알림", "notify", "daily", [since_entry], Notify(message="기간")),
        rule("진입 기한", "stop_strategy", "close", [], StopStrategy(reason="진입 기한")),
    ]
    strategy: Strategy = example_strategy()
    extended: Strategy = strategy.model_copy(update={"rules": [*strategy.rules, *rules]})
    read_back: Strategy = Strategy.model_validate_json(extended.model_dump_json())
    assert read_back == extended
    assert read_back.rules[-5].conditions == [emergency]


def test_json_round_trip_keeps_every_value() -> None:
    strategy: Strategy = example_strategy()
    text: str = strategy.model_dump_json()
    assert '"weight":"1/3"' in text
    assert Strategy.model_validate_json(text) == strategy
