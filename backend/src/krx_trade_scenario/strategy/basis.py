"""기본 안 2판으로 가격과 전략을 계산한다 (docs/strategy/strategy-basis-v2.md 1·2장).

숫자는 AI 가 아니라 이 공식이 정한다. 값은 전략을 쓰는 날의 끝난 일봉으로 한 번 계산한다.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.indicators import moving_average, wilder_atr
from krx_trade_scenario.strategy.model import (
    Action,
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
    Role,
    Rule,
    SellAdded,
    SellAll,
    SellPart,
    StopPrice,
    StopStrategy,
    Strategy,
    Timing,
    Volume,
)
from krx_trade_scenario.strategy.validation import strategy_problems

# 한국거래소 호가 단위 (유가증권·코스닥 공통, 2023-01-25 개편): (이 가격 미만이면, 단위).
TICK_STEPS: tuple[tuple[int, int], ...] = (
    (2_000, 1),
    (5_000, 5),
    (20_000, 10),
    (50_000, 50),
    (200_000, 100),
    (500_000, 500),
)
TOP_TICK: int = 1_000
LOOKBACK_DAYS: int = 20
ATR_DAYS: int = 14
MIN_REWARD_RISK: int = 2
MAX_PLANNED_LOSS: Fraction = Fraction(3, 100)
ADD_VOLUME_TIMES: Fraction = Fraction(3, 2)
ENTRY_DEADLINE_DAYS: int = 5
PERIOD_DAYS: int = 20
SETTLE_DAYS: int = 3
ENTRY: str = "진입"
FIRST_TARGET: str = "1차 목표"
PERIOD_EXIT: str = "기간 매도"
ADDS: tuple[str, str] = ("증액 75%", "증액 100%")
LOSS_CASES: tuple[str, str, str] = ("첫 매수만", "75% 까지", "100% 까지")
TOO_FEW_CANDLES: str = "too_few_candles"


@dataclass(frozen=True)
class BasisValues:
    """20일 평균, 변동 폭(ATR 14), 고점(고점 기간의 최고 종가, 기본 20거래일),
    평균 거래량(20거래일)."""

    ma20: float
    atr: float
    high: int
    avg_volume: float


@dataclass(frozen=True)
class BasisPrices:
    """호가 단위로 내린 가격들. emergency_gap 은 장중 비상 손절의 거리(변동 폭, 원)."""

    entry_low: int
    entry_high: int
    stop: int
    emergency_gap: int | None
    add_cap: int
    raised_stop: int
    add_volume: int
    targets: tuple[int, ...]


@dataclass(frozen=True)
class BasisSettings:
    """기본 안을 바꿔 볼 설정. 기본값이 기본 안 2판이다.

    adds 를 끄면 증액 둘과 증액을 가리키는 규칙(손절선 상향, 돌파 실패 알림)을 뺀다.
    작성 불가 기준은 그대로라 증액 있음·없음이 같은 종목·같은 날을 견준다.
    """

    adds: bool = True
    # 진입 범위: 20일 평균 ± entry_width × 변동 폭.
    entry_width: Fraction = Fraction(1, 2)
    # 손절가: 진입 하단 − stop_distance × 변동 폭.
    stop_distance: Fraction = Fraction(1)
    # 장중 급락 손절: 지금 손절 가격 − emergency_distance × 변동 폭. None 이면 두지 않는다.
    emergency_distance: Fraction | None = Fraction(1)
    # 증액 거래량 기준: 평균 거래량 × add_volume_times.
    add_volume_times: Fraction = ADD_VOLUME_TIMES
    # 고점: 최근 high_days 거래일의 최고 종가.
    high_days: int = LOOKBACK_DAYS
    # 목표: 고점 + 배수 × 오른 폭. 첫째는 증액분, 마지막은 남은 전부, 사이는 남은 것의 절반을 판다.
    target_multiples: tuple[Fraction, ...] = (Fraction(3, 4), Fraction(1), Fraction(3, 2))
    min_reward_risk: Fraction = Fraction(MIN_REWARD_RISK)

    def __post_init__(self) -> None:
        """규칙을 만들 수 없는 설정은 코드의 실수라 ValueError 다."""
        multiples: tuple[Fraction, ...] = self.target_multiples
        if len(multiples) < 2 or list(multiples) != sorted(set(multiples)):
            raise ValueError(f"목표 배수는 둘 이상이고 커지기만 해야 한다: {multiples}")
        if self.high_days < 1:
            raise ValueError(f"고점 기간은 1 이상이어야 한다: {self.high_days}")


@dataclass(frozen=True)
class BasisResult:
    """계산한 값과 가격, 손익비, 계획 손실(투입 금액에 대한 비율), 전략 또는 작성 불가 이유."""

    values: BasisValues
    prices: BasisPrices
    reward_risk: float
    planned_losses: tuple[float, float, float]
    strategy: Strategy | None
    refusals: list[str] = field(default_factory=list)


def tick_size(price: Fraction | float) -> int:
    return next((tick for limit, tick in TICK_STEPS if price < limit), TOP_TICK)


def floor_to_tick(price: Fraction | float) -> int:
    """호가 단위로 내린다. 그 가격대의 단위로 내린 값이 아래 가격대로 넘어가도 그 값을 쓴다."""
    tick: int = tick_size(price)
    return math.floor(price / tick) * tick


def basis_values(
    candles: Sequence[TossCandle], high_days: int = LOOKBACK_DAYS
) -> BasisValues | str:
    """끝난 일봉(오래된 날부터)으로 값을 계산한다. 고점만 high_days 거래일로 본다.

    모자라면 TOO_FEW_CANDLES.
    """
    recent: Sequence[TossCandle] = candles[-LOOKBACK_DAYS:]
    ma20: float | None = moving_average(candles, LOOKBACK_DAYS)
    atr: float | None = wilder_atr(candles, ATR_DAYS)
    if len(recent) < LOOKBACK_DAYS or len(candles) < high_days or ma20 is None or atr is None:
        return TOO_FEW_CANDLES
    average_volume: float = sum(c.volume for c in recent) / LOOKBACK_DAYS
    high: int = max(c.close for c in candles[-high_days:])
    return BasisValues(ma20, atr, high, average_volume)


def basis_prices(values: BasisValues, settings: BasisSettings) -> BasisPrices:
    """공식은 내리기 전 값으로 계산하고, 마지막에 가격마다 한 번 호가 단위로 내린다.

    float 오차로 한 호가 아래로 내려가지 않도록 문자열을 거쳐 Fraction 으로 계산한다.
    증액 거래량 기준은 "평균의 1.5배 이상"이라 올림이다 (내리면 조건이 느슨해진다).
    """
    ma20, atr, high = Fraction(str(values.ma20)), Fraction(str(values.atr)), Fraction(values.high)
    low: Fraction = ma20 - atr * settings.entry_width
    stop: Fraction = low - atr * settings.stop_distance
    rise: Fraction = high - low
    gap: Fraction | None = settings.emergency_distance
    return BasisPrices(
        entry_low=floor_to_tick(low),
        entry_high=floor_to_tick(ma20 + atr * settings.entry_width),
        stop=floor_to_tick(stop),
        emergency_gap=None if gap is None else math.floor(atr * gap),
        add_cap=floor_to_tick(high + atr / 2),
        raised_stop=floor_to_tick(max(stop, high - atr)),
        add_volume=math.ceil(Fraction(str(values.avg_volume)) * settings.add_volume_times),
        targets=tuple(floor_to_tick(high + rise * m) for m in settings.target_multiples),
    )


def reward_risk(prices: BasisPrices) -> Fraction:
    """(1차 목표 − 진입 상단) ÷ (진입 상단 − 손절가). 손실 쪽이 0 이하면 0."""
    risk: int = prices.entry_high - prices.stop
    return Fraction(prices.targets[0] - prices.entry_high, risk) if risk > 0 else Fraction(0)


def planned_losses(prices: BasisPrices) -> tuple[Fraction, Fraction, Fraction]:
    """손절가에 정확히 팔렸다고 본 손실 ÷ 투입 금액. 가장 불리한 가격에 샀다고 본다:
    첫 매수는 진입 상단, 증액은 증액 상한. 증액한 뒤의 손절은 올린 손절가다."""
    upper: int = prices.entry_high
    cap: int = prices.add_cap
    first: Fraction = Fraction(1, 3) * Fraction(upper - prices.stop, upper)
    first_after_raise: Fraction = Fraction(1, 3) * Fraction(upper - prices.raised_stop, upper)
    per_add: Fraction = Fraction(cap - prices.raised_stop, cap)
    return (
        first,
        first_after_raise + Fraction(5, 12) * per_add,
        first_after_raise + Fraction(2, 3) * per_add,
    )


def unusable_prices(prices: BasisPrices) -> list[str]:
    """전략을 만들 수 없는 값: 가격이나 증액 거래량 기준이 0 이하.

    변동 폭이 너무 크거나 20일 동안 거래가 없으면 생긴다.
    모델 검사의 예외 대신 작성 불가로 돌려준다.
    """
    numbers: dict[str, int] = {
        "진입 하단": prices.entry_low,
        "손절가": prices.stop,
        "증액 거래량 기준": prices.add_volume,
        "1차 목표": prices.targets[0],
    }
    return [f"{name}이 0 이하다: {value}" for name, value in numbers.items() if value <= 0]


def refusals_of(values: BasisValues, prices: BasisPrices, minimum: Fraction) -> list[str]:
    """기본 안의 작성 불가 기준: 고점이 진입 범위 안, 손익비가 하한(minimum) 미만,
    계획 손실 3% 초과."""
    found: list[str] = []
    if values.high <= prices.entry_high:
        found.append(f"고점({values.high})이 진입 상단({prices.entry_high}) 이하다")
    ratio: Fraction = reward_risk(prices)
    if ratio < minimum:
        found.append(f"손익비가 {float(minimum):g} 미만이다: {float(ratio):.2f}")
    for case, loss in zip(LOSS_CASES, planned_losses(prices), strict=True):
        if loss > MAX_PLANNED_LOSS:
            found.append(f"{case}의 계획 손실이 3% 를 넘는다: {float(loss) * 100:.2f}%")
    return found


def make_rule(
    name: str,
    role: Role,
    timing: Timing,
    conditions: list[Condition],
    action: Action,
    once: bool = True,
    after: tuple[str, ...] = (),
    blocked_by: tuple[str, ...] = (),
) -> Rule:
    return Rule(
        name=name,
        role=role,
        timing=timing,
        conditions=conditions,
        action=action,
        once=once,
        after=list(after),
        blocked_by=list(blocked_by),
    )


def entry_and_stop_rules(prices: BasisPrices) -> list[Rule]:
    """진입(1/3), 진입 기한, 손절(종가, 시가, 장중 급락). 손절은 지금 손절 가격을 본다.

    장중 급락 손절은 거리가 있을 때만 둔다.
    """
    in_range: PriceRange = PriceRange(low=prices.entry_low, high=prices.entry_high)
    deadline: DaysSinceApproval = DaysSinceApproval(days=ENTRY_DEADLINE_DAYS)
    stop: StopPrice = StopPrice()
    third: BuyUpTo = BuyUpTo(weight=Fraction(1, 3))
    stop_now: StopStrategy = StopStrategy(reason="진입 기한")
    return [
        make_rule(ENTRY, "entry", "intraday", [in_range], third),
        make_rule("진입 기한", "stop_strategy", "close", [deadline], stop_now, blocked_by=(ENTRY,)),
        make_rule(
            "손절 종가", "stop_loss", "close", [Close(op="lt", target=stop)], SellAll(), False
        ),
        make_rule(
            "손절 시가", "stop_loss", "open", [Price(op="lte", target=stop)], SellAll(), False
        ),
        *plunge_rules(prices.emergency_gap),
    ]


def plunge_rules(gap: int | None) -> list[Rule]:
    """장중 급락 손절: 지금 손절 가격 − gap 이하. gap 이 없으면 두지 않는다."""
    if gap is None:
        return []
    plunge: Price = Price(op="lte", target=StopPrice(minus=gap))
    return [make_rule("손절 장중 급락", "stop_loss", "intraday", [plunge], SellAll(), False)]


def add_rules(values: BasisValues, prices: BasisPrices) -> list[Rule]:
    """증액 둘(고점 초과 + 거래량 → 75%, 고점 위 3거래일 → 100%), 증액 뒤 손절선 상향."""
    under_cap: Close = Close(op="lte", target=prices.add_cap)
    volume: Volume = Volume(shares=prices.add_volume)
    breakout: list[Condition] = [Close(op="gt", target=values.high), under_cap, volume]
    streak: CloseStreak = CloseStreak(op="gt", price=values.high, days=SETTLE_DAYS)
    to_75: BuyUpTo = BuyUpTo(weight=Fraction(3, 4))
    to_100: BuyUpTo = BuyUpTo(weight=Fraction(1))
    raise_stop: RaiseStop = RaiseStop(price=prices.raised_stop)
    after_entry: tuple[str, ...] = (ENTRY,)
    until_target: tuple[str, ...] = (FIRST_TARGET, PERIOD_EXIT)
    return [
        make_rule(ADDS[0], "add", "close", breakout, to_75, True, after_entry, until_target),
        make_rule(
            ADDS[1], "add", "close", [streak, under_cap], to_100, True, after_entry, until_target
        ),
        make_rule("손절선 상향", "raise_stop", "intraday", [], raise_stop, after=ADDS),
    ]


def target_rules(prices: BasisPrices) -> list[Rule]:
    """1차 목표(증액분), 그 사이 목표(남은 것의 절반), 마지막 목표(남은 전부, 최종 목표)."""
    first, *middle, last = prices.targets
    rules: list[Rule] = [
        make_rule(FIRST_TARGET, "target", "intraday", reach(first), SellAdded(price=first))
    ]
    for step, price in enumerate(middle, start=2):
        half: SellPart = SellPart(percent=50, price=price)
        rules.append(make_rule(f"{step}차 목표", "target", "intraday", reach(price), half))
    final: str = f"{len(prices.targets)}차 목표"
    rules.append(
        make_rule(final, "final_target", "intraday", reach(last), SellAll(price=last), False)
    )
    return rules


def reach(price: int) -> list[Condition]:
    return [Price(op="gte", target=price)]


def period_exit_rule() -> Rule:
    """기간: 첫 매수 뒤 20거래일이 지난 날(21일째) 장 시작에 남은 보유를 모두 시장가로 판다.

    그날 장 시작 확인을 놓쳤거나 일부만 팔렸으면 다음 장 시작에 남은 보유를 판다 (once=False).
    """
    since_entry: DaysSinceRule = DaysSinceRule(rule=ENTRY, days=PERIOD_DAYS)
    return make_rule(PERIOD_EXIT, "time_exit", "open", [since_entry], SellAll(), once=False)


def alert(
    name: str, timing: Timing, condition: Condition, message: str, after: tuple[str, ...] = ()
) -> Rule:
    return make_rule(name, "notify", timing, [condition], Notify(message=message), after=after)


def alert_rules(values: BasisValues, adds: bool) -> list[Rule]:
    """청산을 검토하라는 알림. 주문은 없다."""
    loss: Financial = Financial(item="operating_income", op="lt", value=1)
    shrink: FinancialVsYearAgo = FinancialVsYearAgo(item="operating_income", op="lt")
    holder: Disclosure = Disclosure(type="largest_holder_change")
    selling: NetSellStreak = NetSellStreak(investor="foreign", days=3)
    return [
        alert("실적 알림 적자", "daily", loss, "최근 분기 영업이익이 0 이하다"),
        alert("실적 알림 감소", "daily", shrink, "최근 분기 영업이익이 전년 같은 분기보다 적다"),
        alert("최대주주 알림", "daily", holder, "최대주주 지분 변동 공시가 나왔다"),
        *(breakout_failure_alerts(values) if adds else []),
        alert("외국인 순매도 알림", "daily", selling, "외국인이 3거래일 연속 순매도했다"),
    ]


def breakout_failure_alerts(values: BasisValues) -> list[Rule]:
    """증액 뒤 고점 아래로 마감하면 알린다. 증액을 끈 전략에는 없다."""
    below: Close = Close(op="lt", target=values.high)
    message: str = f"증액 뒤 고점 {values.high}원 아래로 마감했다"
    return [alert("돌파 실패 알림", "close", below, message, ADDS)]


def basis_strategy(
    stock_code: str, values: BasisValues, prices: BasisPrices, settings: BasisSettings
) -> Strategy:
    adds: list[Rule] = add_rules(values, prices) if settings.adds else []
    rules: list[Rule] = entry_and_stop_rules(prices) + adds
    rules += target_rules(prices) + [period_exit_rule()] + alert_rules(values, settings.adds)
    return Strategy(
        stock_code=stock_code, period_days=PERIOD_DAYS, initial_stop=prices.stop, rules=rules
    )


def build_strategy(
    stock_code: str,
    values: BasisValues,
    current_price: int,
    settings: BasisSettings = BasisSettings(),
) -> BasisResult:
    """기본 안의 전략. 작성 불가 이유가 하나라도 있으면 strategy 는 None."""
    prices: BasisPrices = basis_prices(values, settings)
    unusable: list[str] = unusable_prices(prices)
    if unusable:
        return BasisResult(values, prices, 0.0, (0.0, 0.0, 0.0), None, unusable)
    strategy: Strategy = basis_strategy(stock_code, values, prices, settings)
    refusals: list[str] = refusals_of(values, prices, settings.min_reward_risk) + strategy_problems(
        strategy, current_price
    )
    losses: tuple[float, ...] = tuple(float(loss) for loss in planned_losses(prices))
    ratio: float = float(reward_risk(prices))
    kept: Strategy | None = None if refusals else strategy
    return BasisResult(values, prices, ratio, (losses[0], losses[1], losses[2]), kept, refusals)
