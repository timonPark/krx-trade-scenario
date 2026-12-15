"""기본 안 2판(docs/strategy/strategy-basis-v2.md)으로 가격과 전략을 계산한다 (#103)."""

from datetime import date, timedelta
from fractions import Fraction

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.strategy.basis import (
    BasisResult,
    BasisValues,
    basis_values,
    build_strategy,
    floor_to_tick,
)
from krx_trade_scenario.strategy.model import (
    BuyUpTo,
    Close,
    CloseStreak,
    Condition,
    DaysSinceApproval,
    DaysSinceRule,
    Disclosure,
    Financial,
    FinancialVsYearAgo,
    NetSellStreak,
    Notify,
    Price,
    PriceRange,
    RaiseStop,
    Rule,
    SellAdded,
    SellAll,
    SellPart,
    StopPrice,
    StopStrategy,
    Timing,
    Volume,
)
from krx_trade_scenario.strategy.validation import strategy_problems
from tests.strategy_examples import rule

# 기본 안 3장의 셀트리온 가정 값.
CELLTRION: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=216_000, avg_volume=700_000)
NOW: int = 206_000


def result_of(values: BasisValues = CELLTRION, current_price: int = NOW) -> BasisResult:
    return build_strategy("068270", values, current_price)


def test_prices_of_the_celltrion_example() -> None:
    prices = result_of().prices
    assert (prices.entry_low, prices.entry_high) == (205_000, 208_000)
    assert (prices.stop, prices.emergency_gap) == (202_000, 3_000)
    assert (prices.add_cap, prices.raised_stop, prices.add_volume) == (217_500, 213_000, 1_050_000)
    assert prices.targets == (224_000, 227_000, 232_500)


def test_reward_and_planned_losses_of_the_celltrion_example() -> None:
    """손익비는 호가로 내린 1차 목표 224,000원으로: 16,000 ÷ 6,000 = 2.67."""
    result: BasisResult = result_of()
    assert round(result.reward_risk, 2) == 2.67
    assert [round(loss * 100, 2) for loss in result.planned_losses] == [0.96, 0.06, 0.58]
    assert result.refusals == []


def test_prices_are_floored_to_the_tick() -> None:
    assert [floor_to_tick(p) for p in (224_250, 199_050, 49_999, 1_999.9, 500_999)] == [
        224_000,
        199_000,
        49_950,
        1_999,
        500_000,
    ]


def test_high_inside_the_entry_range_is_refused() -> None:
    low_high: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=208_000, avg_volume=700_000)
    assert "고점(208000)이 진입 상단(208000) 이하다" in result_of(low_high).refusals


def test_reward_below_two_is_refused() -> None:
    near_high: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=212_000, avg_volume=700_000)
    result: BasisResult = result_of(near_high)
    assert any(r.startswith("손익비가 2 미만이다") for r in result.refusals)
    assert result.strategy is None


def test_planned_loss_over_three_percent_is_refused() -> None:
    """변동 폭이 평균의 5% 면 첫 매수만의 계획 손실이 1/3 × 10,000 ÷ 102,500 ≈ 3.25%."""
    wild: BasisValues = BasisValues(ma20=100_000, atr=5_000, high=120_000, avg_volume=1_000_000)
    result: BasisResult = result_of(wild, current_price=100_000)
    assert "첫 매수만의 계획 손실이 3% 를 넘는다: 3.25%" in result.refusals


def test_entry_far_from_the_current_price_is_refused() -> None:
    assert (
        "진입 가격 205000~208000 이 현재가 180000 의 ±10% 밖이다"
        in result_of(current_price=180_000).refusals
    )


STOP: StopPrice = StopPrice()
ADDS: list[str] = ["증액 75%", "증액 100%"]
GATE: dict[str, list[str]] = {"after": ["진입"], "blocked_by": ["1차 목표"]}


def expected_entry_and_stops() -> list[Rule]:
    """기본 안 2.2·2.3 을 셀트리온 가정 값으로 손으로 옮긴 것."""
    in_range: PriceRange = PriceRange(low=205_000, high=208_000)
    plunge: Price = Price(op="lte", target=StopPrice(minus=3_000))
    stop_now: StopStrategy = StopStrategy(reason="진입 기한")
    return [
        rule("진입", "entry", "intraday", [in_range], BuyUpTo(weight=Fraction(1, 3))),
        rule(
            "진입 기한",
            "stop_strategy",
            "close",
            [DaysSinceApproval(days=5)],
            stop_now,
            blocked_by=["진입"],
        ),
        rule("손절 종가", "stop_loss", "close", [Close(op="lt", target=STOP)], SellAll(), False),
        rule("손절 시가", "stop_loss", "open", [Price(op="lte", target=STOP)], SellAll(), False),
        rule("손절 장중 급락", "stop_loss", "intraday", [plunge], SellAll(), False),
    ]


def expected_adds() -> list[Rule]:
    """기본 안 2.4 (증액 상한 217,500, 거래량 1,050,000, 올린 손절 213,000)."""
    cap: Close = Close(op="lte", target=217_500)
    breakout: list[Condition] = [Close(op="gt", target=216_000), cap, Volume(shares=1_050_000)]
    settled: list[Condition] = [CloseStreak(op="gt", price=216_000, days=3), cap]
    raised: RaiseStop = RaiseStop(price=213_000)
    return [
        rule("증액 75%", "add", "close", breakout, BuyUpTo(weight=Fraction(3, 4)), **GATE),
        rule("증액 100%", "add", "close", settled, BuyUpTo(weight=Fraction(1)), **GATE),
        rule("손절선 상향", "raise_stop", "intraday", [], raised, after=ADDS),
    ]


def expected_targets() -> list[Rule]:
    """기본 안 2.6 의 목표 셋 (224,000 · 227,000 · 232,500)."""

    def reach(price: int) -> list[Condition]:
        return [Price(op="gte", target=price)]

    half: SellPart = SellPart(percent=50, price=227_000)
    last: SellAll = SellAll(price=232_500)
    return [
        rule("1차 목표", "target", "intraday", reach(224_000), SellAdded(price=224_000)),
        rule("2차 목표", "target", "intraday", reach(227_000), half),
        rule("3차 목표", "final_target", "intraday", reach(232_500), last, False),
    ]


ALERTS: list[tuple[str, Timing, Condition, str]] = [
    (
        "기간 알림",
        "daily",
        DaysSinceRule(rule="진입", days=20),
        "보유 이유를 다시 볼 때다 (첫 매수 뒤 20거래일)",
    ),
    (
        "실적 알림 적자",
        "daily",
        Financial(item="operating_income", op="lt", value=1),
        "최근 분기 영업이익이 0 이하다",
    ),
    (
        "실적 알림 감소",
        "daily",
        FinancialVsYearAgo(item="operating_income", op="lt"),
        "최근 분기 영업이익이 전년 같은 분기보다 적다",
    ),
    (
        "최대주주 알림",
        "daily",
        Disclosure(type="largest_holder_change"),
        "최대주주 지분 변동 공시가 나왔다",
    ),
    (
        "돌파 실패 알림",
        "close",
        Close(op="lt", target=216_000),
        "증액 뒤 고점 216000원 아래로 마감했다",
    ),
    (
        "외국인 순매도 알림",
        "daily",
        NetSellStreak(investor="foreign", days=3),
        "외국인이 3거래일 연속 순매도했다",
    ),
]


def expected_alerts() -> list[Rule]:
    """기본 안 2.6 의 기간 알림과 청산 검토 알림. 돌파 실패만 증액 뒤에 본다."""
    return [
        rule(
            name,
            "notify",
            timing,
            [condition],
            Notify(message=message),
            after=ADDS if name == "돌파 실패 알림" else [],
        )
        for name, timing, condition, message in ALERTS
    ]


def test_strategy_rules_match_the_basis() -> None:
    result: BasisResult = result_of()
    assert result.strategy is not None
    expected: list[Rule] = expected_entry_and_stops() + expected_adds() + expected_targets()
    assert result.strategy.rules == expected + expected_alerts()
    assert (result.strategy.period_days, result.strategy.initial_stop) == (20, 202_000)


def test_built_strategy_passes_validation() -> None:
    result: BasisResult = result_of()
    assert result.strategy is not None
    assert strategy_problems(result.strategy, NOW) == []


def candles_from(closes: list[int], volumes: list[int]) -> list[TossCandle]:
    first: date = date(2026, 11, 1)
    return [
        TossCandle(
            day=first + timedelta(days=i), open=c, high=c + 1_000, low=c - 1_000, close=c, volume=v
        )
        for i, (c, v) in enumerate(zip(closes, volumes, strict=True))
    ]


def test_values_from_twenty_finished_candles() -> None:
    closes: list[int] = [200_000 + 500 * i for i in range(19)] + [205_000]
    volumes: list[int] = [600_000] * 10 + [800_000] * 10
    values = basis_values(candles_from(closes, volumes))
    assert isinstance(values, BasisValues)
    assert values.high == 209_000
    assert values.avg_volume == 700_000
    assert values.ma20 == sum(closes) / 20


def test_nineteen_candles_are_too_few() -> None:
    assert basis_values(candles_from([200_000] * 19, [1] * 19)) == "too_few_candles"
