"""REQUIREMENTS.md 7장 예시 전략(셀트리온)을 전략 모델로 옮긴 본보기.

TRD 5장 옮김표의 열세 줄이 들어 있다.
"""

from fractions import Fraction

from krx_trade_scenario.strategy.model import (
    Action,
    BuyUpTo,
    CashConversionWorse,
    Close,
    CloseStreak,
    Condition,
    DaysSinceRule,
    Disclosure,
    Financial,
    Indicator,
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
    Strategy,
    Timing,
    Volume,
)

ENTRY: str = "진입"
ADD_BREAKOUT: str = "증액 216,000원 돌파"
ADD_SETTLED: str = "증액 3거래일 안착"
FIRST_TARGET: str = "1차 목표"
FINAL_TARGET: str = "2차 목표 233,000원"
ADDS: list[str] = [ADD_BREAKOUT, ADD_SETTLED]
# 6번 손절선 상향의 값 (#100 에서 정함): "직전 지지"를 진입 범위(205,000~208,000원)로
# 보고 그 아래 끝.
RAISED_STOP: int = 205_000


def rule(
    name: str,
    role: Role,
    timing: Timing,
    conditions: list[Condition],
    action: Action,
    once: bool = True,
    after: list[str] | None = None,
    blocked_by: list[str] | None = None,
) -> Rule:
    """본보기를 짧게 쓰려는 도우미. 위치 인자 다섯과 선택 인자 셋."""
    return Rule(
        name=name,
        role=role,
        timing=timing,
        conditions=conditions,
        action=action,
        once=once,
        after=after or [],
        blocked_by=blocked_by or [],
    )


def notify(name: str, timing: Timing, condition: Condition, after: list[str] | None = None) -> Rule:
    return rule(name, "notify", timing, [condition], Notify(message=name), after=after)


def premise_rules() -> list[Rule]:
    """전제: 작성 뒤 어긋나면 알림."""
    margin: Financial = Financial(item="operating_margin", op="lt", value=30.0, basis="standalone")
    return [
        notify("전제 영업이익률 30% 미만", "daily", margin),
        notify("전제 현금 전환 악화", "daily", CashConversionWorse()),
    ]


def entry_and_stop_rules() -> list[Rule]:
    """1 진입, 2 손절 (종가, 시가)."""
    entry_range: PriceRange = PriceRange(low=205_000, high=208_000)
    below_close: Close = Close(op="lt", target=StopPrice())
    open_below: Price = Price(op="lte", target=StopPrice())
    return [
        rule(ENTRY, "entry", "intraday", [entry_range], BuyUpTo(weight=Fraction(1, 3))),
        rule("손절 종가", "stop_loss", "close", [below_close], SellAll(), once=False),
        rule("손절 시가", "stop_loss", "open", [open_below], SellAll(), once=False),
    ]


def add_rules() -> list[Rule]:
    """3 증액 두 단계. 150% 이상 금지는 누적 비중의 상한(100%)이 지킨다."""
    breakout: list[Condition] = [Close(op="gte", target=216_000), Volume(shares=1_000_000)]
    streak: CloseStreak = CloseStreak(op="gte", price=216_000, days=3)
    settled: list[Condition] = [
        streak,
        Indicator(name="rsi14", op="gt", value=76.7, on="streak_start"),
    ]
    to_75: BuyUpTo = BuyUpTo(weight=Fraction(3, 4))
    to_100: BuyUpTo = BuyUpTo(weight=Fraction(1))
    return [
        rule(
            ADD_BREAKOUT, "add", "close", breakout, to_75, after=[ENTRY], blocked_by=[FIRST_TARGET]
        ),
        rule(
            ADD_SETTLED, "add", "close", settled, to_100, after=[ENTRY], blocked_by=[FIRST_TARGET]
        ),
    ]


def target_rules() -> list[Rule]:
    """4 1차 목표, 5 2차 목표 두 단계, 6 손절선 상향."""

    def reach(price: int) -> list[Condition]:
        return [Price(op="gte", target=price)]

    half_at_226: SellPart = SellPart(percent=50, price=226_000)
    return [
        rule(FIRST_TARGET, "target", "intraday", reach(224_000), SellAdded(price=224_000)),
        rule("2차 목표 226,000원", "target", "intraday", reach(226_000), half_at_226),
        rule(FINAL_TARGET, "final_target", "intraday", reach(233_000), SellAll(price=233_000)),
        rule("손절선 상향", "raise_stop", "intraday", [], RaiseStop(price=RAISED_STOP), after=ADDS),
    ]


def review_rules() -> list[Rule]:
    """7 즉시 청산 검토, 8 기간."""
    return [
        notify("청산 검토 정기공시 정정", "daily", Disclosure(type="periodic_correction")),
        notify("청산 검토 최대주주 지분 변동", "daily", Disclosure(type="largest_holder_change")),
        notify("청산 검토 박스 재진입", "close", Close(op="lt", target=216_000), after=ADDS),
        notify("청산 검토 외국인 순매도", "daily", NetSellStreak(investor="foreign", days=3)),
        notify("기간 재점검", "daily", DaysSinceRule(rule=ENTRY, days=20)),
    ]


def example_strategy() -> Strategy:
    rules: list[Rule] = premise_rules() + entry_and_stop_rules() + add_rules() + target_rules()
    rules += review_rules()
    return Strategy(stock_code="068270", period_days=20, initial_stop=201_500, rules=rules)
