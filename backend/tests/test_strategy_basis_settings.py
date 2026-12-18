"""기본 안의 숫자를 설정으로 받기 (#138). 기본 안 4장 "과거 자료로 가릴 것"의 견줄 값.

본보기 값: 20일 평균 206,500, 변동 폭 3,000, 고점 216,000, 평균 거래량 700,000.
가격은 호가 단위(200,000~500,000원은 500원)로 내린다.
"""

from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction

import pytest

from krx_trade_scenario.backtest.replay import (
    ReplaySettings,
    Running,
    StockHistory,
    eligible_flags,
    screen_stock,
    step,
)
from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.strategy.basis import (
    TOO_FEW_CANDLES,
    BasisPrices,
    BasisResult,
    BasisSettings,
    BasisValues,
    basis_values,
    build_strategy,
)
from krx_trade_scenario.strategy.conditions import Progress
from krx_trade_scenario.strategy.judge import CheckResult, Order, judge_rules
from krx_trade_scenario.strategy.model import Price, Rule, SellAdded, SellAll, StopPrice, Strategy
from krx_trade_scenario.strategy.validation import strategy_problems
from tests.test_history_replay import rising_then_flat_history
from tests.test_strategy_basis_scenario import ADDED, VALUES, data_at
from tests.test_strategy_eligibility import RISING

NOW: int = 206_000


def result_with(values: BasisValues = VALUES, **settings: object) -> BasisResult:
    return build_strategy("068270", values, NOW, BasisSettings(**settings))


def test_기본값은_기본_안_2판의_가격이다() -> None:
    prices: BasisPrices = result_with().prices
    assert (prices.entry_low, prices.entry_high, prices.stop) == (205_000, 208_000, 202_000)
    assert prices.targets == (224_000, 227_000, 232_500)
    assert (prices.emergency_gap, prices.add_volume) == (3_000, 1_050_000)


def test_진입_범위의_폭() -> None:
    """± 0.25 × 3,000 = 750 → 205,750·207,250, 손절 205,750 − 3,000 = 202,750 (내림 202,500)."""
    narrow: BasisPrices = result_with(entry_width=Fraction(1, 4)).prices
    assert (narrow.entry_low, narrow.entry_high, narrow.stop) == (205_500, 207_000, 202_500)
    wide: BasisPrices = result_with(entry_width=Fraction(3, 4)).prices
    assert (wide.entry_low, wide.entry_high, wide.stop) == (204_000, 208_500, 201_000)


def test_폭과_거리를_바꿔도_증액_상한과_올린_손절가는_고점으로_정한다() -> None:
    """증액 상한 216,000 + 1,500 = 217,500, 올린 손절가 max(손절가, 216,000 − 3,000) = 213,000."""
    for changed in (
        result_with(entry_width=Fraction(1, 4)),
        result_with(stop_distance=Fraction(3, 2)),
    ):
        assert (changed.prices.add_cap, changed.prices.raised_stop) == (217_500, 213_000)


def test_손절가의_거리() -> None:
    """205,000 − 1.5 × 3,000 = 200,500."""
    assert result_with(stop_distance=Fraction(3, 2)).prices.stop == 200_500


def test_장중_손절의_거리와_없음() -> None:
    half: BasisResult = result_with(emergency_distance=Fraction(1, 2))
    assert half.prices.emergency_gap == 1_500
    assert half.strategy is not None
    plunge: Rule = next(r for r in half.strategy.rules if r.name == "손절 장중 급락")
    assert plunge.conditions == [Price(op="lte", target=StopPrice(minus=1_500))]
    none: BasisResult = result_with(emergency_distance=None)
    assert none.prices.emergency_gap is None
    assert none.strategy is not None
    assert "손절 장중 급락" not in [r.name for r in none.strategy.rules]


def test_돌파_거래량() -> None:
    """700,000 × 1.25 = 875,000, × 1.75 = 1,225,000."""
    assert result_with(add_volume_times=Fraction(5, 4)).prices.add_volume == 875_000
    assert result_with(add_volume_times=Fraction(7, 4)).prices.add_volume == 1_225_000


def test_고점을_보는_기간() -> None:
    """60거래일 전에 230,000 이 있고 최근 20거래일은 200,000~209,500."""
    first: date = date(2026, 9, 1)
    closes: list[int] = [230_000] + [200_000] * 39 + [200_000 + 500 * i for i in range(20)]
    candles: list[TossCandle] = [
        TossCandle(first + timedelta(days=i), c, c, c, c, 1_000) for i, c in enumerate(closes)
    ]
    twenty: BasisValues | str = basis_values(candles)
    sixty: BasisValues | str = basis_values(candles, high_days=60)
    assert not isinstance(twenty, str) and not isinstance(sixty, str)
    assert (twenty.high, sixty.high) == (209_500, 230_000)
    assert sixty.ma20 == twenty.ma20
    assert basis_values(candles[1:], high_days=60) == TOO_FEW_CANDLES


def two_step() -> Strategy:
    result: BasisResult = result_with(target_multiples=(Fraction(1, 2), Fraction(1)))
    assert result.strategy is not None
    return result.strategy


def test_목표_두_단계는_증액분과_남은_전부를_판다() -> None:
    """216,000 + 0.5 × 11,000 = 221,500, + 1.0 × 11,000 = 227,000."""
    targets: list[Rule] = [r for r in two_step().rules if r.role in ("target", "final_target")]
    assert [(r.name, r.role, r.action) for r in targets] == [
        ("1차 목표", "target", SellAdded(price=221_500)),
        ("2차 목표", "final_target", SellAll(price=227_000)),
    ]
    assert strategy_problems(two_step(), NOW) == []


def test_목표_두_단계의_판정() -> None:
    first: CheckResult = judge_rules(
        two_step(), data_at("intraday", price=221_500), ADDED, 3_000_000
    )
    assert first.orders == [Order("1차 목표", "sell", 6, "limit", 221_500)]
    sold_added: Progress = replace(
        ADDED, executed={**ADDED.executed, "1차 목표": date(2026, 12, 10)}, holding=4, added=0
    )
    last: CheckResult = judge_rules(
        two_step(), data_at("intraday", price=227_000), sold_added, 3_000_000
    )
    assert last.orders == [Order("2차 목표", "sell", 4, "limit", 227_000)]


def test_손익비_하한() -> None:
    """고점 213,000: 1차 목표 213,000 + 0.75 × 8,000 = 219,000, 손익비 11,000 ÷ 6,000 = 1.83."""
    lower: BasisValues = replace(VALUES, high=213_000)
    strict: BasisResult = result_with(lower)
    loose: BasisResult = result_with(lower, min_reward_risk=Fraction(3, 2))
    assert strict.strategy is None and any("손익비가 2 미만" in r for r in strict.refusals)
    assert loose.strategy is not None
    much_lower: BasisValues = replace(VALUES, high=210_000)
    looser: BasisResult = result_with(much_lower, min_reward_risk=Fraction(3, 2))
    assert any("손익비가 1.5 미만" in r for r in looser.refusals)


def test_다시_돌리기는_넘긴_설정으로_전략을_쓴다() -> None:
    """150일 상승 끝: 20일 평균 163,950, 변동 폭 100. 진입 상단 163,950 + 0.25 × 100 → 163,900."""
    history: StockHistory = rising_then_flat_history()
    today: int = len(RISING)
    narrow: ReplaySettings = ReplaySettings(basis=BasisSettings(entry_width=Fraction(1, 4)))
    running: Running | None = step(
        history, today, None, narrow, eligible_flags(screen_stock(history, None))
    )
    default: Running | None = step(
        history, today, None, ReplaySettings(), eligible_flags(screen_stock(history, None))
    )
    assert running is not None and default is not None
    assert (running.basis.prices.entry_high, default.basis.prices.entry_high) == (163_900, 164_000)


def test_다시_돌리기는_넘긴_고점_기간으로_값을_계산한다() -> None:
    """일봉 150개라 고점 기간 200 이면 값을 계산하지 못해 전략을 쓰지 않는다."""
    history: StockHistory = rising_then_flat_history()
    today: int = len(RISING)
    long_high: ReplaySettings = ReplaySettings(basis=BasisSettings(high_days=200))
    assert (
        step(history, today, None, long_high, eligible_flags(screen_stock(history, None))) is None
    )
    assert (
        step(history, today, None, ReplaySettings(), eligible_flags(screen_stock(history, None)))
        is not None
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"target_multiples": (Fraction(1),)},
        {"target_multiples": (Fraction(1), Fraction(1, 2))},
        {"high_days": 0},
    ],
)
def test_규칙을_만들_수_없는_설정은_받지_않는다(changes: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        BasisSettings(**changes)
