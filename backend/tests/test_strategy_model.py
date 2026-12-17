"""전략 모델과 반드시 갖는 것의 검증 (#100). 예시 전략 본보기는 tests/strategy_examples.py."""

from fractions import Fraction

import pytest
from pydantic import ValidationError

from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    Close,
    CloseStreak,
    Condition,
    DaysSinceRule,
    FinancialVsYearAgo,
    Notify,
    Price,
    PriceRange,
    RaiseStop,
    Role,
    Rule,
    SellAll,
    StopPrice,
    StopStrategy,
    Strategy,
)
from krx_trade_scenario.strategy.validation import strategy_problems
from tests.strategy_examples import (
    ADD_BREAKOUT,
    ENTRY,
    FINAL_TARGET,
    example_strategy,
    rule,
)

CURRENT_PRICE: int = 206_000
STOP_CLOSE: str = "손절 종가"


def without_role(strategy: Strategy, role: Role) -> Strategy:
    rules: list[Rule] = [each for each in strategy.rules if each.role != role]
    return strategy.model_copy(update={"rules": rules})


def with_rule(strategy: Strategy, name: str, **changes: object) -> Strategy:
    rules: list[Rule] = [
        each.model_copy(update=changes) if each.name == name else each for each in strategy.rules
    ]
    return strategy.model_copy(update={"rules": rules})


def with_extra(*extra: Rule) -> Strategy:
    strategy: Strategy = example_strategy()
    return strategy.model_copy(update={"rules": [*strategy.rules, *extra]})


def with_entry_range(low: int, high: int) -> Strategy:
    """진입 범위만 바꾼 본보기. 처음 손절 가격은 범위 아래로 둔다."""
    entry_range: list[Condition] = [PriceRange(low=low, high=high)]
    changed: Strategy = with_rule(example_strategy(), ENTRY, conditions=entry_range)
    return changed.model_copy(update={"initial_stop": low - 1_000})


def problems_of(strategy: Strategy) -> list[str]:
    return strategy_problems(strategy, CURRENT_PRICE)


def test_example_strategy_passes() -> None:
    assert problems_of(example_strategy()) == []


def test_example_strategy_holds_the_thirteen_lines_as_sixteen_rules() -> None:
    """전제는 알림 둘, 2 손절은 종가·시가, 5 2차 목표는 두 단계, 7 청산 검토는 넷이 된다.

    150% 금지는 규칙이 아니라 누적 비중의 상한(100%)이다.
    """
    names: list[str] = [each.name for each in example_strategy().rules]
    assert len(names) == len(set(names)) == 16


def test_without_an_entry_is_refused() -> None:
    problems: list[str] = problems_of(without_role(example_strategy(), "entry"))
    assert "진입 규칙이 하나여야 한다 (0개)" in problems


def test_two_entries_are_refused() -> None:
    entry: Rule = next(each for each in example_strategy().rules if each.name == ENTRY)
    doubled: Strategy = with_extra(entry.model_copy(update={"name": "진입 둘"}))
    assert "진입 규칙이 하나여야 한다 (2개)" in problems_of(doubled)


def test_without_a_stop_loss_is_refused() -> None:
    assert "손절 규칙이 없다" in problems_of(without_role(example_strategy(), "stop_loss"))


def test_without_a_final_target_is_refused() -> None:
    problems: list[str] = problems_of(without_role(example_strategy(), "final_target"))
    assert "최종 목표 규칙이 하나여야 한다 (0개)" in problems


def test_two_final_targets_are_refused() -> None:
    second: Rule = rule("최종 둘", "final_target", "intraday", [], SellAll(price=240_000))
    assert "최종 목표 규칙이 하나여야 한다 (2개)" in problems_of(with_extra(second))


def test_final_target_must_sell_everything_at_a_price() -> None:
    market: Strategy = with_rule(example_strategy(), FINAL_TARGET, action=SellAll())
    assert "최종 목표 규칙은 지정가로 전량 매도해야 한다" in problems_of(market)


def test_without_a_period_cannot_be_made() -> None:
    data: dict[str, object] = example_strategy().model_dump()
    with pytest.raises(ValidationError):
        Strategy.model_validate({**data, "period_days": 0})
    del data["period_days"]
    with pytest.raises(ValidationError):
        Strategy.model_validate(data)


def test_stock_codes_are_six_digits_or_capital_letters() -> None:
    data: dict[str, object] = example_strategy().model_dump()
    assert Strategy.model_validate({**data, "stock_code": "00680K"}).stock_code == "00680K"
    for wrong in ("0068k0", "12345", "1234567"):
        with pytest.raises(ValidationError):
            Strategy.model_validate({**data, "stock_code": wrong})


def test_stop_not_below_entry_is_refused() -> None:
    strategy: Strategy = example_strategy().model_copy(update={"initial_stop": 205_000})
    message: str = (
        "처음 손절 가격(205000) < 진입 범위(205000~208000) < 최종 목표가(233000) 가 아니다"
    )
    assert message in problems_of(strategy)


def test_entry_not_below_final_target_is_refused() -> None:
    low_target: list[Condition] = [Price(op="gte", target=208_000)]
    strategy: Strategy = with_rule(
        example_strategy(), FINAL_TARGET, conditions=low_target, action=SellAll(price=208_000)
    )
    message: str = (
        "처음 손절 가격(201500) < 진입 범위(205000~208000) < 최종 목표가(208000) 가 아니다"
    )
    assert message in problems_of(strategy)


def test_reversed_price_range_cannot_be_made() -> None:
    with pytest.raises(ValidationError, match="가격 범위가 뒤집혔다: 208000~205000"):
        PriceRange(low=208_000, high=205_000)


def test_entry_without_exactly_one_range_is_refused() -> None:
    two_ranges: list[Condition] = [PriceRange(low=205_000, high=206_000)] * 2
    message: str = "진입 규칙에는 가격 범위 조건이 하나여야 한다"
    assert message in problems_of(with_rule(example_strategy(), ENTRY, conditions=[]))
    assert message in problems_of(with_rule(example_strategy(), ENTRY, conditions=two_ranges))


def test_buying_outside_entry_and_add_is_refused() -> None:
    sneaky: Rule = rule("알림 매수", "notify", "daily", [], BuyUpTo(weight=Fraction(2)))
    assert "'알림 매수' 의 행동 buy_up_to 은 notify 에 맞지 않는다" in problems_of(
        with_extra(sneaky)
    )


def test_stop_loss_must_sell_everything_at_market() -> None:
    notifying: Strategy = with_rule(example_strategy(), STOP_CLOSE, action=Notify(message="x"))
    at_a_price: Strategy = with_rule(example_strategy(), STOP_CLOSE, action=SellAll(price=201_500))
    assert f"'{STOP_CLOSE}' 의 행동 notify 은 stop_loss 에 맞지 않는다" in problems_of(notifying)
    assert f"'{STOP_CLOSE}' 손절은 시장가여야 한다" in problems_of(at_a_price)


def period_exit(sell: SellAll | None = None, days: int = 20) -> Rule:
    condition: DaysSinceRule = DaysSinceRule(rule="진입", days=days)
    return rule("기간 매도", "time_exit", "open", [condition], sell or SellAll())


def test_a_period_exit_sells_everything_at_market_after_the_period() -> None:
    assert problems_of(with_extra(period_exit())) == []
    at_a_price: list[str] = problems_of(with_extra(period_exit(SellAll(price=210_000))))
    assert "'기간 매도' 기간 매도는 시장가여야 한다" in at_a_price
    buying: Rule = rule("기간 매도", "time_exit", "open", [], BuyUpTo(weight=Fraction(1)))
    assert "'기간 매도' 의 행동 buy_up_to 은 time_exit 에 맞지 않는다" in problems_of(
        with_extra(buying)
    )
    assert "'기간 매도' 의 거래일 수 19 이 기간 20 과 다르다" in problems_of(
        with_extra(period_exit(days=19))
    )


def test_a_period_exit_counts_from_the_entry() -> None:
    no_count: Rule = rule("기간 매도", "time_exit", "open", [], SellAll())
    from_target: Rule = rule(
        "기간 매도", "time_exit", "open", [DaysSinceRule(rule="1차 목표", days=20)], SellAll()
    )
    missing: str = "'기간 매도' 에 진입 뒤 거래일 조건이 없다"
    assert missing in problems_of(with_extra(no_count))
    assert missing in problems_of(with_extra(from_target))


def test_stop_loss_conditions_must_follow_the_stop_price() -> None:
    fixed: list[Condition] = [Close(op="lt", target=250_000)]
    strategy: Strategy = with_rule(example_strategy(), STOP_CLOSE, conditions=fixed)
    assert f"'{STOP_CLOSE}' 의 손절 조건은 지금 손절 가격을 가리켜야 한다" in problems_of(strategy)


def test_raised_stop_must_stay_between_the_stop_and_the_final_target() -> None:
    for price in (201_500, 233_000):
        strategy: Strategy = with_rule(
            example_strategy(), "손절선 상향", action=RaiseStop(price=price)
        )
        message: str = (
            f"'손절선 상향' 의 손절 가격 {price} 이 처음 손절 가격과 최종 목표가 사이가 아니다"
        )
        assert message in problems_of(strategy)


def test_weights_that_shrink_or_stay_are_refused() -> None:
    for weight, shown in ((Fraction(1, 4), "1/4"), (Fraction(1, 3), "1/3")):
        strategy: Strategy = with_rule(
            example_strategy(), ADD_BREAKOUT, action=BuyUpTo(weight=weight)
        )
        assert f"누적 비중이 늘지 않는다: 1/3 → {shown}" in problems_of(strategy)


def test_weights_over_all_or_not_positive_are_refused() -> None:
    over: Strategy = with_rule(
        example_strategy(), ADD_BREAKOUT, action=BuyUpTo(weight=Fraction(3, 2))
    )
    zero: Strategy = with_rule(example_strategy(), ENTRY, action=BuyUpTo(weight=Fraction(0)))
    assert "누적 비중이 100% 를 넘는다: 3/2" in problems_of(over)
    assert "누적 비중이 0 이하다: 0" in problems_of(zero)


def test_unknown_rule_names_are_refused() -> None:
    strategy: Strategy = with_rule(
        example_strategy(), ADD_BREAKOUT, after=["없는 규칙"], blocked_by=["또 없는 규칙"]
    )
    problems: list[str] = problems_of(strategy)
    assert f"'{ADD_BREAKOUT}' 의 선행 규칙 '없는 규칙' 이 없다" in problems
    assert f"'{ADD_BREAKOUT}' 의 막는 규칙 '또 없는 규칙' 이 없다" in problems


def test_unknown_rule_in_a_condition_is_refused() -> None:
    unknown: list[Condition] = [DaysSinceRule(rule="없는 규칙", days=20)]
    strategy: Strategy = with_rule(example_strategy(), "기간 재점검", conditions=unknown)
    assert "'기간 재점검' 의 조건의 규칙 '없는 규칙' 이 없다" in problems_of(strategy)


def test_rule_pointing_at_itself_is_refused() -> None:
    strategy: Strategy = with_rule(example_strategy(), ADD_BREAKOUT, after=[ADD_BREAKOUT])
    assert f"'{ADD_BREAKOUT}' 의 선행 규칙 가 자기 자신이다" in problems_of(strategy)


def test_duplicate_rule_names_are_refused() -> None:
    copy: Rule = rule(ENTRY, "notify", "daily", [], Notify(message="x"))
    assert f"규칙 이름 '{ENTRY}' 이 겹친다" in problems_of(with_extra(copy))


def test_entry_far_from_the_current_price_is_refused() -> None:
    message: str = "진입 가격 205000~208000 이 현재가 186000 의 ±10% 밖이다"
    assert message in strategy_problems(example_strategy(), 186_000)


def test_entry_exactly_ten_percent_below_passes() -> None:
    strategy: Strategy = with_entry_range(180_000, 200_000)
    assert strategy_problems(strategy, 200_000) == []
    assert strategy_problems(strategy, 200_010) == [
        "진입 가격 180000~200000 이 현재가 200010 의 ±10% 밖이다"
    ]


def test_entry_exactly_ten_percent_above_passes() -> None:
    strategy: Strategy = with_entry_range(200_000, 220_000)
    assert strategy_problems(strategy, 200_000) == []
    assert strategy_problems(strategy, 199_990) == [
        "진입 가격 200000~220000 이 현재가 199990 의 ±10% 밖이다"
    ]


def test_basis_conditions_and_actions_can_be_written() -> None:
    """기본 안 2판이 쓰는 조건·행동 다섯 가지를 담고 JSON 으로 오가도 같다."""
    emergency: Price = Price(op="lte", target=StopPrice(minus=3_000))
    above_high: CloseStreak = CloseStreak(op="gt", price=216_000, days=3)
    earnings: FinancialVsYearAgo = FinancialVsYearAgo(item="operating_income", op="gte")
    since_entry: DaysSinceRule = DaysSinceRule(rule=ENTRY, days=20)
    strategy: Strategy = with_extra(
        rule("장중 비상 손절", "stop_loss", "intraday", [emergency], SellAll(), once=False),
        rule("증액 100%", "add", "close", [above_high], BuyUpTo(weight=Fraction(1))),
        rule("실적 알림", "notify", "daily", [earnings], Notify(message="실적")),
        rule("기간 알림", "notify", "daily", [since_entry], Notify(message="기간")),
        rule("진입 기한", "stop_strategy", "close", [], StopStrategy(reason="진입 기한")),
    )
    read_back: Strategy = Strategy.model_validate_json(strategy.model_dump_json())
    assert read_back == strategy
    assert read_back.rules[-5].conditions == [emergency]


def test_json_round_trip_keeps_every_value() -> None:
    strategy: Strategy = example_strategy()
    text: str = strategy.model_dump_json()
    assert '"weight":"1/3"' in text
    assert Strategy.model_validate_json(text) == strategy
