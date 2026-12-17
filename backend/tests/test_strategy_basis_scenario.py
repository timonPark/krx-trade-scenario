"""기본 안 2판으로 만든 전략의 시나리오 (#108). docs/strategy/strategy-basis-v2.md 2·3장.

셀트리온 가정 값(20일 평균 206,500, 변동 폭 3,000, 고점 216,000, 평균 거래량 700,000)으로
build_strategy 한 전략을 judge_rules 에 넣는다. 투입 금액 3,000,000원, 진행은 손으로 적어 넘긴다.
"""

from dataclasses import replace
from datetime import date, timedelta

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, Period, QuarterReport
from krx_trade_scenario.strategy.basis import BasisResult, BasisValues, build_strategy
from krx_trade_scenario.strategy.conditions import MarketData
from krx_trade_scenario.strategy.judge import CheckResult, Order, Progress, judge_rules
from krx_trade_scenario.strategy.model import Strategy, Timing
from tests.test_strategy_conditions import BASE, candles_with_closes

TODAY: date = BASE.today
APPROVED: date = date(2026, 12, 1)
COMMITTED_AMOUNT: int = 3_000_000
VALUES: BasisValues = BasisValues(ma20=206_500, atr=3_000, high=216_000, avg_volume=700_000)
START: Progress = Progress(
    executed={},
    bought=0,
    holding=0,
    added=0,
    stop_price=202_000,
    approved_on=APPROVED,
    days_since_approval=10,
)
# 진입 4주(206,000원 = 824,000원) 뒤.
ENTERED: Progress = replace(START, executed={"진입": APPROVED}, bought=824_000, holding=4)
# 증액 75% 6주(216,500원 = 1,299,000원) 뒤.
ADDED: Progress = Progress(
    executed={"진입": APPROVED, "증액 75%": date(2026, 12, 8)},
    bought=2_123_000,
    holding=10,
    added=6,
    stop_price=202_000,
    approved_on=APPROVED,
    days_since_approval=10,
)


def basis_strategy() -> Strategy:
    result: BasisResult = build_strategy("068270", VALUES, 206_000)
    assert result.strategy is not None
    return result.strategy


def data_at(*timings: Timing, **changes: object) -> MarketData:
    return replace(BASE, timings=frozenset(timings), **changes)


def judge_basis(data: MarketData, progress: Progress) -> CheckResult:
    return judge_rules(basis_strategy(), data, progress, COMMITTED_AMOUNT)


def test_기본안_진입_205000_208000_에서_3분의_1_매수() -> None:
    """1,000,000원 ÷ 205,000원 = 4.87 → 4주, ÷ 208,000원 = 4.80 → 4주."""
    for price in (205_000, 208_000):
        result: CheckResult = judge_basis(data_at("intraday", price=price), START)
        assert result.orders == [Order("진입", "buy", 4, "limit", price)]
    for outside in (204_999, 208_001):
        assert judge_basis(data_at("intraday", price=outside), START).orders == []


def test_기본안_진입_기한_5거래일이면_중단() -> None:
    deadline: MarketData = data_at("close", close=210_000)
    day_5: Progress = replace(START, days_since_approval=5)
    assert judge_basis(deadline, day_5).stop_reason == "진입 기한"
    assert judge_basis(deadline, replace(START, days_since_approval=4)).stop_reason is None
    assert judge_basis(deadline, replace(ENTERED, days_since_approval=5)).stop_reason is None


def test_기본안_손절_종가_202000_미만과_시가_202000_이하() -> None:
    sell_close: list[Order] = [Order("손절 종가", "sell", 4, "market", None)]
    assert judge_basis(data_at("close", close=201_999), ENTERED).orders == sell_close
    assert judge_basis(data_at("close", close=202_000), ENTERED).orders == []
    sell_open: list[Order] = [Order("손절 시가", "sell", 4, "market", None)]
    assert judge_basis(data_at("open", price=202_000), ENTERED).orders == sell_open
    assert judge_basis(data_at("open", price=202_001), ENTERED).orders == []


def test_기본안_장중_급락_199000_이하면_손절() -> None:
    """지금 손절 가격 202,000 − 변동 폭 3,000 = 199,000."""
    sell_all: list[Order] = [Order("손절 장중 급락", "sell", 4, "market", None)]
    assert judge_basis(data_at("intraday", price=199_000), ENTERED).orders == sell_all
    assert judge_basis(data_at("intraday", price=199_001), ENTERED).orders == []


def breakout(close: int, volume: int) -> MarketData:
    return data_at("close", price=close, close=close, volume=volume)


def test_기본안_증액_75퍼센트_고점_초과_거래량_1050000() -> None:
    """3,000,000 × 3/4 − 824,000 = 1,426,000원 ÷ 216,500원 = 6.59 → 6주."""
    assert judge_basis(breakout(216_500, 1_050_000), ENTERED).orders == [
        Order("증액 75%", "buy", 6, "limit", 216_500)
    ]
    for close, volume in ((216_000, 1_050_000), (217_501, 1_050_000), (216_500, 1_049_999)):
        assert judge_basis(breakout(close, volume), ENTERED).orders == []


def test_기본안_증액_100퍼센트_고점_위_3거래일() -> None:
    """75% 없이 1/3 만 있어도 100% 까지.

    3,000,000 − 824,000 = 2,176,000원 ÷ 216,500원 = 10.05 → 10주.
    """
    settled: list[TossCandle] = candles_with_closes([210_000] * 20 + [216_500, 216_500])
    data: MarketData = replace(breakout(216_500, 500_000), candles=settled)
    assert judge_basis(data, ENTERED).orders == [Order("증액 100%", "buy", 10, "limit", 216_500)]
    two_days: list[TossCandle] = candles_with_closes([210_000] * 21 + [216_500])
    assert judge_basis(replace(data, candles=two_days), ENTERED).orders == []


def test_기본안_증액_뒤_손절선을_213000으로_올리고_그_아래면_손절() -> None:
    assert judge_basis(data_at("intraday", price=216_000), ADDED).new_stop_price == 213_000
    raise_ran: dict[str, date] = {**ADDED.executed, "손절선 상향": TODAY}
    raised: Progress = replace(ADDED, executed=raise_ran, stop_price=213_000)
    sell_all: list[Order] = [Order("손절 종가", "sell", 10, "market", None)]
    assert judge_basis(data_at("close", close=212_999), raised).orders == sell_all
    assert judge_basis(data_at("close", close=213_000), raised).orders == []


def test_기본안_1차_목표_224000_에서_증액분만_팔고_증액을_멈춘다() -> None:
    assert judge_basis(data_at("intraday", price=224_000), ADDED).orders == [
        Order("1차 목표", "sell", 6, "limit", 224_000)
    ]
    assert judge_basis(data_at("intraday", price=223_999), ADDED).orders == []
    # 증액 전에 1차 목표가 실행된 경우: 누적 매수액이 진입분뿐이라, 막지 않으면 증액이 6주 나간다.
    sold: Progress = replace(ENTERED, executed={"진입": APPROVED, "1차 목표": TODAY})
    assert judge_basis(breakout(216_500, 1_050_000), sold).orders == []


def test_기본안_2차_227000_에서_절반_3차_232500_에서_전부() -> None:
    first_ran: dict[str, date] = {**ADDED.executed, "1차 목표": TODAY}
    sold_first: Progress = replace(ADDED, executed=first_ran, holding=4, added=0)
    assert judge_basis(data_at("intraday", price=227_000), sold_first).orders == [
        Order("2차 목표", "sell", 2, "limit", 227_000)
    ]
    assert judge_basis(data_at("intraday", price=226_999), sold_first).orders == []
    half_ran: dict[str, date] = {**first_ran, "2차 목표": TODAY}
    sold_half: Progress = replace(sold_first, executed=half_ran, holding=2)
    assert judge_basis(data_at("intraday", price=232_500), sold_half).orders == [
        Order("3차 목표", "sell", 2, "limit", 232_500)
    ]
    assert judge_basis(data_at("intraday", price=232_499), sold_half).orders == []


def test_기본안_기간_첫_매수_뒤_20거래일이_지나면_21일째_장_시작에_전부_판다() -> None:
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    day_21: Progress = replace(ADDED, executed={"진입": days[-20].day})
    day_20: Progress = replace(ADDED, executed={"진입": days[-19].day})
    opening: MarketData = data_at("open", price=206_000, candles=days)
    assert judge_basis(opening, day_21).orders == [Order("기간 매도", "sell", 10, "market", None)]
    assert judge_basis(opening, day_20).orders == []


def test_기본안_1차_목표로_판_뒤_21일째에는_남은_수량만_판다() -> None:
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    first_ran: dict[str, date] = {"진입": days[-20].day, "1차 목표": days[-5].day}
    sold_first: Progress = replace(ADDED, executed=first_ran, holding=4, added=0)
    opening: MarketData = data_at("open", price=206_000, candles=days)
    assert judge_basis(opening, sold_first).orders == [
        Order("기간 매도", "sell", 4, "market", None)
    ]


def day_21_progress(**changes: object) -> tuple[MarketData, Progress]:
    """첫 매수 뒤 20거래일이 지난 날의 장 시작 확인 자료와 증액까지 한 진행 상태."""
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    return data_at("open", price=206_000, candles=days), replace(
        ADDED, executed={"진입": days[-20].day}, **changes
    )


def test_기본안_21일째를_놓쳤으면_22일째_장_시작에_판다() -> None:
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    day_22: Progress = replace(ADDED, executed={"진입": days[-21].day})
    opening: MarketData = data_at("open", price=206_000, candles=days)
    assert judge_basis(opening, day_22).orders == [Order("기간 매도", "sell", 10, "market", None)]


def test_기본안_기간_매도가_일부만_팔렸으면_다음_장_시작에_남은_수량을_판다() -> None:
    opening, day_22 = day_21_progress(holding=3, added=0)
    partly: Progress = replace(day_22, executed={**day_22.executed, "기간 매도": TODAY})
    assert judge_basis(opening, partly).orders == [Order("기간 매도", "sell", 3, "market", None)]


def test_기본안_보유가_없으면_21일째에_팔지_않는다() -> None:
    opening, sold_out = day_21_progress(holding=0, added=0)
    assert judge_basis(opening, sold_out).orders == []


def test_기본안_21일째_시가가_손절가_이하면_손절만_나간다() -> None:
    opening, day_21 = day_21_progress()
    low_open: MarketData = replace(opening, price=202_000)
    assert judge_basis(low_open, day_21).orders == [Order("손절 시가", "sell", 10, "market", None)]


def test_기본안_21일째_시가가_목표가_위여도_기간_매도로_전부_판다() -> None:
    opening, day_21 = day_21_progress()
    gap_up: MarketData = replace(opening, timings=frozenset({"open", "intraday"}), price=233_000)
    assert judge_basis(gap_up, day_21).orders == [Order("기간 매도", "sell", 10, "market", None)]


def test_기본안_기간_매도_뒤에는_증액하지_않는다() -> None:
    ran: dict[str, date] = {"진입": APPROVED, "기간 매도": TODAY}
    sold: Progress = replace(ENTERED, executed=ran, holding=0)
    assert judge_basis(breakout(216_500, 1_050_000), sold).orders == []
    settled: list[TossCandle] = candles_with_closes([206_000] * 27 + [216_500] * 3)
    added_ran: dict[str, date] = {**ran, "증액 75%": APPROVED}
    after_75: Progress = replace(ADDED, executed=added_ran, holding=0)
    streak: MarketData = replace(breakout(216_500, 500_000), candles=settled)
    assert judge_basis(streak, after_75).orders == []


def test_기본안_청산_검토_알림은_주문_없이_알리기만_한다() -> None:
    zero: dict[str, Amount] = {"operating_income": Amount(0, 0)}
    loss: QuarterReport = QuarterReport("2026Q3", "latest", zero, (None, None))
    holder: DisclosureRecord = DisclosureRecord(TODAY, "대량보유", "지분공시", True)
    first: date = TODAY - timedelta(days=3)
    selling: list[Flow] = [Flow(first + timedelta(days=i), -1, 0) for i in range(3)]
    daily: CheckResult = judge_basis(
        data_at("daily", reports=[loss], disclosures=[holder], flows=selling), ADDED
    )
    expected: set[str] = {
        "최근 분기 영업이익이 0 이하다",
        "최대주주 지분 변동 공시가 나왔다",
        "외국인이 3거래일 연속 순매도했다",
    }
    assert expected <= set(daily.notices)
    failed: CheckResult = judge_basis(data_at("close", close=215_999), ADDED)
    assert "증액 뒤 고점 216000원 아래로 마감했다" in failed.notices
    assert daily.orders == [] and failed.orders == []


def test_기본안_진입과_장중_급락이_함께_맞으면_손절만() -> None:
    """기본 안의 규칙만으로는 생기지 않는 조합이다 (처음 손절선 202,000 − 3,000 = 199,000 은
    진입 하단 아래이고, 올린 손절선은 진입 뒤에만 생긴다). 판정 순서를 확인하려고 지금 손절 가격을
    210,000 으로 두어 장중 급락선 207,000 이 진입 범위 안에 들게 했다."""
    high_stop: Progress = replace(START, holding=2, stop_price=210_000)
    result: CheckResult = judge_basis(data_at("intraday", price=206_000), high_stop)
    assert result.orders == [Order("손절 장중 급락", "sell", 2, "market", None)]
    assert {r.name: r.note for r in result.rules}["진입"] == "sell_first"


def test_기본안_2차_목표는_남은_수량의_절반을_버림() -> None:
    """1차 목표 뒤 5주가 남았으면 5 × 50% = 2.5 → 2주."""
    first_ran: dict[str, date] = {**ADDED.executed, "1차 목표": TODAY}
    five_left: Progress = replace(ADDED, executed=first_ran, holding=5, added=0)
    assert judge_basis(data_at("intraday", price=227_000), five_left).orders == [
        Order("2차 목표", "sell", 2, "limit", 227_000)
    ]


def test_기본안_실적_알림_감소는_흑자여도_전년보다_적으면() -> None:
    def quarter(period: Period, income: int) -> QuarterReport:
        values: dict[str, Amount] = {"operating_income": Amount(income, income)}
        return QuarterReport("2026Q3", period, values, (None, None))

    smaller: list[QuarterReport] = [quarter("latest", 99), quarter("year_ago", 100)]
    shrink: CheckResult = judge_basis(data_at("daily", reports=smaller), ADDED)
    assert "최근 분기 영업이익이 전년 같은 분기보다 적다" in shrink.notices
    assert "최근 분기 영업이익이 0 이하다" not in shrink.notices
    equal: list[QuarterReport] = [quarter("latest", 100), quarter("year_ago", 100)]
    same: CheckResult = judge_basis(data_at("daily", reports=equal), ADDED)
    assert same.notices == []
    assert shrink.orders == []


def test_기본안_청산_검토_조건이_아니면_알리지_않는다() -> None:
    """영업이익 1원, 최대주주 아닌 공시, 순매도 2일, 고점과 같은 마감, 증액 전 216,000 아래 마감."""
    one: dict[str, Amount] = {"operating_income": Amount(1, 1)}
    one_won: QuarterReport = QuarterReport("2026Q3", "latest", one, (None, None))
    other: DisclosureRecord = DisclosureRecord(
        TODAY, "임원ㆍ주요주주특정증권등소유상황보고서", "지분공시", False
    )
    first: date = TODAY - timedelta(days=3)
    nets: tuple[int, int, int] = (5, -1, -1)
    two_days: list[Flow] = [Flow(first + timedelta(days=i), n, 0) for i, n in enumerate(nets)]
    data: MarketData = data_at("daily", reports=[one_won], disclosures=[other], flows=two_days)
    daily: CheckResult = judge_basis(data, ADDED)
    assert daily.notices == []
    assert judge_basis(data_at("close", close=216_000), ADDED).notices == []
    assert judge_basis(data_at("close", close=215_999), ENTERED).notices == []


def test_기본안_증액_100퍼센트도_상한과_1차_목표_뒤_막힘을_지킨다() -> None:
    settled: list[TossCandle] = candles_with_closes([210_000] * 20 + [216_500, 216_500])
    over_cap: MarketData = replace(breakout(217_501, 500_000), candles=settled)
    assert judge_basis(over_cap, ENTERED).orders == []
    touching: list[TossCandle] = candles_with_closes([210_000] * 20 + [216_000, 216_500])
    assert judge_basis(replace(breakout(216_500, 500_000), candles=touching), ENTERED).orders == []
    sold: Progress = replace(ENTERED, executed={"진입": APPROVED, "1차 목표": TODAY})
    result: CheckResult = judge_basis(replace(breakout(216_500, 500_000), candles=settled), sold)
    assert result.orders == []
    assert {r.name: r.note for r in result.rules}["증액 100%"] == "blocked"


def test_기본안_손절선을_올리면_장중_급락선도_210000으로_오른다() -> None:
    """올린 손절가는 보유 전체에 적용된다: 213,000 − 3,000 = 210,000."""
    raise_ran: dict[str, date] = {**ADDED.executed, "손절선 상향": TODAY}
    raised: Progress = replace(ADDED, executed=raise_ran, stop_price=213_000)
    sell_all: list[Order] = [Order("손절 장중 급락", "sell", 10, "market", None)]
    assert judge_basis(data_at("intraday", price=210_000), raised).orders == sell_all
    assert judge_basis(data_at("intraday", price=210_001), raised).orders == []
    assert judge_basis(data_at("intraday", price=216_000), ENTERED).new_stop_price is None
