"""기본 안 2판(docs/strategy/strategy-basis-v2.md)으로 가격과 전략을 계산한다 (#103)."""

from datetime import date, timedelta
from fractions import Fraction

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.strategy.basis import (
    TOO_FEW_CANDLES,
    BasisPrices,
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
    prices: BasisPrices = result_of().prices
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
    result: BasisResult = result_of(low_high)
    assert "고점(208000)이 진입 상단(208000) 이하다" in result.refusals
    assert result.strategy is None


def test_reward_below_two_is_refused() -> None:
    near_high: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=212_000, avg_volume=700_000)
    result: BasisResult = result_of(near_high)
    assert "손익비가 2 미만이다: 1.50" in result.refusals
    assert result.strategy is None


def test_planned_loss_over_three_percent_is_refused() -> None:
    """변동 폭이 평균의 5% 면 첫 매수만의 계획 손실이 1/3 × 10,000 ÷ 102,500 ≈ 3.25%."""
    wild: BasisValues = BasisValues(ma20=100_000, atr=5_000, high=120_000, avg_volume=1_000_000)
    result: BasisResult = result_of(wild, current_price=100_000)
    assert "첫 매수만의 계획 손실이 3% 를 넘는다: 3.25%" in result.refusals
    assert result.strategy is None


def test_entry_far_from_the_current_price_is_refused() -> None:
    refusals: list[str] = result_of(current_price=180_000).refusals
    assert "진입 가격 205000~208000 이 현재가 180000 의 ±10% 밖이다" in refusals
    assert result_of(current_price=180_000).strategy is None


STOP: StopPrice = StopPrice()
ADDS: list[str] = ["증액 75%", "증액 100%"]
GATE: dict[str, list[str]] = {"after": ["진입"], "blocked_by": ["1차 목표", "기간 매도"]}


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


def expected_period_exit() -> list[Rule]:
    """기본 안 2.6 의 기간: 첫 매수 뒤 20거래일이 지난 날(21일째) 장 시작에 남은 보유를 판다."""
    since_entry: DaysSinceRule = DaysSinceRule(rule="진입", days=20)
    return [rule("기간 매도", "time_exit", "open", [since_entry], SellAll(), False)]


ALERTS: list[tuple[str, Timing, Condition, str]] = [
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
    """기본 안 2.6 의 청산 검토 알림. 돌파 실패만 증액 뒤에 본다."""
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
    expected += expected_period_exit()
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
    values: BasisValues | str = basis_values(candles_from(closes, volumes))
    assert isinstance(values, BasisValues)
    assert values.high == 209_000
    assert values.avg_volume == 700_000
    assert values.ma20 == sum(closes) / 20


def test_nineteen_candles_are_too_few() -> None:
    assert basis_values(candles_from([200_000] * 19, [1] * 19)) == TOO_FEW_CANDLES


def test_formulas_use_the_unrounded_entry_low() -> None:
    """진입 하단 205,300원(내리기 전)으로: 1차 목표 214,500 + 0.75 × 9,200 = 221,400 → 221,000원.

    내린 205,000원으로 오른 폭을 재면 221,500원이 되어 손익비가 1.92 에서 2.00 으로 부푼다.
    """
    values: BasisValues = BasisValues(ma20=206_900, atr=3_200, high=214_500, avg_volume=700_000)
    result: BasisResult = result_of(values)
    assert result.prices.targets[0] == 221_000
    assert result.prices.stop == 202_000
    assert "손익비가 2 미만이다: 1.92" in result.refusals


def test_stop_comes_from_the_unrounded_entry_low() -> None:
    """내리기 전 진입 하단 204,900원 − 3,200 = 201,700 → 201,500원. 진입 하단 자체는
    204,500원으로 내려 보인다 (20만 원 위는 500원 단위)."""
    values: BasisValues = BasisValues(ma20=206_500, atr=3_200, high=216_000, avg_volume=700_000)
    prices: BasisPrices = result_of(values).prices
    assert (prices.entry_low, prices.stop) == (204_500, 201_500)


def test_add_volume_rounds_up() -> None:
    """평균 700,001주의 1.5배는 1,050,001.5주라 1,050,002주 이상이어야 한다."""
    values: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=216_000, avg_volume=700_001)
    assert result_of(values).prices.add_volume == 1_050_002


def test_reward_exactly_two_passes() -> None:
    """1차 목표 213,600 + 0.75 × 8,600 = 220,050 → 220,000원. (220,000 − 208,000) ÷ 6,000 = 2."""
    values: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=213_600, avg_volume=700_000)
    result: BasisResult = result_of(values)
    assert result.reward_risk == 2
    assert result.refusals == []
    assert result.strategy is not None


def test_later_planned_losses_and_all_reasons_are_reported() -> None:
    """변동 폭 4%, 고점이 진입 상단 바로 위: 첫 매수는 2.61% 로 통과, 증액 뒤가 넘는다."""
    values: BasisValues = BasisValues(ma20=100_000, atr=4_000, high=102_100, avg_volume=500_000)
    result: BasisResult = result_of(values, current_price=100_000)
    assert "75% 까지의 계획 손실이 3% 를 넘는다: 3.68%" in result.refusals
    assert "100% 까지의 계획 손실이 3% 를 넘는다: 5.12%" in result.refusals
    assert any(r.startswith("손익비가 2 미만이다") for r in result.refusals)
    assert not any(r.startswith("첫 매수만") for r in result.refusals)
    assert result.strategy is None


def test_unusable_values_are_refused_without_an_error() -> None:
    no_trades: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=216_000, avg_volume=0)
    wild: BasisValues = BasisValues(ma20=10_000, atr=30_000, high=12_000, avg_volume=1_000)
    assert result_of(no_trades).refusals == ["증액 거래량 기준이 0 이하다: 0"]
    assert result_of(no_trades).strategy is None
    assert "손절가이 0 이하다: -35000" in result_of(wild, current_price=10_000).refusals


def test_values_use_the_last_twenty_candles() -> None:
    """종가가 500원씩 오르고 고가·저가가 ±1,000원이라 날마다의 변동 폭은 2,000원이다."""
    closes: list[int] = [195_000 + 500 * i for i in range(25)]
    volumes: list[int] = [9_999_999] * 5 + [600_000] * 10 + [800_000] * 10
    values: BasisValues | str = basis_values(candles_from(closes, volumes))
    assert isinstance(values, BasisValues)
    assert (values.atr, values.avg_volume, values.high) == (2_000, 700_000, 207_000)
