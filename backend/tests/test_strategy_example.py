"""REQUIREMENTS.md 7장 예시 전략(셀트리온) 13줄 시나리오 (#107).

TRD 5장 "예시 전략을 이 구조로 옮긴 결과" 표의 줄마다 테스트 하나다. 본보기는
tests/strategy_examples.py. 투입 금액은 3,000,000원이고,
줄 사이의 진행은 진행 상태를 손으로 적어 넘긴다.
"""

from dataclasses import replace
from datetime import date, timedelta
from fractions import Fraction

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, QuarterReport
from krx_trade_scenario.strategy.conditions import MarketData
from krx_trade_scenario.strategy.judge import CheckResult, Order, Progress, judge_rules
from krx_trade_scenario.strategy.model import BuyUpTo, Rule, Strategy, Timing
from krx_trade_scenario.strategy.validation import strategy_problems
from tests.strategy_examples import (
    ADD_BREAKOUT,
    ADD_SETTLED,
    ENTRY,
    FINAL_TARGET,
    FIRST_TARGET,
    example_strategy,
)
from tests.test_strategy_conditions import BASE, breakout_candles, candles_with_closes, report

TODAY: date = BASE.today
COMMITTED_AMOUNT: int = 3_000_000
APPROVED: date = date(2026, 12, 1)
BEFORE_ENTRY: Progress = Progress(
    executed={},
    bought=0,
    holding=0,
    added=0,
    stop_price=201_500,
    approved_on=APPROVED,
    days_since_approval=10,
)
# 진입 4주(206,000원 = 824,000원) 뒤.
ENTERED: Progress = replace(BEFORE_ENTRY, executed={ENTRY: APPROVED}, bought=824_000, holding=4)
# 증액 216,000원 돌파 6주(1,296,000원) 뒤.
ADDED: Progress = Progress(
    executed={ENTRY: APPROVED, ADD_BREAKOUT: date(2026, 12, 8)},
    bought=2_120_000,
    holding=10,
    added=6,
    stop_price=201_500,
    approved_on=APPROVED,
    days_since_approval=10,
)


def data_at(*timings: Timing, **changes: object) -> MarketData:
    return replace(BASE, timings=frozenset(timings), **changes)


def judge_example(data: MarketData, progress: Progress) -> CheckResult:
    return judge_rules(example_strategy(), data, progress, COMMITTED_AMOUNT)


def test_예시_전제_영업이익률_30_미만과_현금_전환_악화면_알림() -> None:
    low_margin: list[QuarterReport] = [QuarterReport("2026Q3", "latest", {}, (29.99, 35.0))]
    assert (
        "전제 영업이익률 30% 미만"
        in judge_example(data_at("daily", reports=low_margin), ADDED).notices
    )
    enough: list[QuarterReport] = [QuarterReport("2026Q3", "latest", {}, (30.0, 30.0))]
    assert (
        "전제 영업이익률 30% 미만"
        not in judge_example(data_at("daily", reports=enough), ADDED).notices
    )
    keys: tuple[str, ...] = ("revenue", "receivables", "operating_cash_flow", "operating_income")
    latest: QuarterReport = report("latest", dict(zip(keys, (1000, 150, 50, 120), strict=True)))
    year_ago: QuarterReport = report("year_ago", dict(zip(keys, (1000, 100, 80, 100), strict=True)))
    result: CheckResult = judge_example(data_at("daily", reports=[latest, year_ago]), ADDED)
    assert "전제 현금 전환 악화" in result.notices
    assert result.orders == []
    steady: QuarterReport = report("latest", dict(zip(keys, (1000, 100, 50, 120), strict=True)))
    calm: CheckResult = judge_example(data_at("daily", reports=[steady, year_ago]), ADDED)
    assert "전제 현금 전환 악화" not in calm.notices


def test_예시_1_진입_205000_208000_에서_3분의_1_매수() -> None:
    """3,000,000 × 1/3 = 1,000,000원 ÷ 206,000원 = 4.85 → 4주."""
    result: CheckResult = judge_example(data_at("intraday", price=206_000), BEFORE_ENTRY)
    assert result.orders == [Order(ENTRY, "buy", 4, "limit", 206_000)]
    for edge in (205_000, 208_000):
        assert judge_example(data_at("intraday", price=edge), BEFORE_ENTRY).orders[0].rule == ENTRY
    for outside in (204_999, 208_001):
        assert judge_example(data_at("intraday", price=outside), BEFORE_ENTRY).orders == []


def test_예시_2_손절_종가_201500_하회() -> None:
    sell_all: list[Order] = [Order("손절 종가", "sell", 4, "market", None)]
    assert judge_example(data_at("close", close=201_499), ENTERED).orders == sell_all
    assert judge_example(data_at("close", close=201_500), ENTERED).orders == []


def test_예시_2_손절_시가가_그_아래에서_열리면() -> None:
    sell_all: list[Order] = [Order("손절 시가", "sell", 4, "market", None)]
    assert judge_example(data_at("open", price=201_500), ENTERED).orders == sell_all
    assert judge_example(data_at("open", price=201_501), ENTERED).orders == []


def test_예시_3_증액_216000_종가_돌파_거래량_100만주면_75퍼센트() -> None:
    """3,000,000 × 3/4 − 824,000 = 1,426,000원 ÷ 216,000원 = 6.6 → 6주."""
    breakout: MarketData = data_at("close", price=216_000, close=216_000, volume=1_000_000)
    assert judge_example(breakout, ENTERED).orders == [
        Order(ADD_BREAKOUT, "buy", 6, "limit", 216_000)
    ]
    thin: MarketData = data_at("close", price=216_000, close=216_000, volume=999_999)
    assert judge_example(thin, ENTERED).orders == []
    under: MarketData = data_at("close", price=215_999, close=215_999, volume=1_000_000)
    assert judge_example(under, ENTERED).orders == []


def test_예시_3_증액_3거래일_안착_돌파일_RSI_76_7_초과면_100퍼센트() -> None:
    """3,000,000 − 2,120,000 = 880,000원 ÷ 216,500원 = 4.06 → 4주.

    돌파일 RSI 가 정확히 76.7 이면 사지 않는다."""
    above: MarketData = data_at(
        "close", price=216_500, close=216_500, candles=breakout_candles(768, 232, 1)
    )
    assert judge_example(above, ADDED).orders == [Order(ADD_SETTLED, "buy", 4, "limit", 216_500)]
    exactly: MarketData = replace(above, candles=breakout_candles(767, 233, 1))
    assert judge_example(exactly, ADDED).orders == []
    two_days: MarketData = replace(above, candles=breakout_candles(768, 232, 0))
    assert judge_example(two_days, ADDED).orders == []


def test_예시_3_150퍼센트_이상_금지는_누적_비중_상한() -> None:
    strategy: Strategy = example_strategy()
    too_much: BuyUpTo = BuyUpTo(weight=Fraction(3, 2))
    rules: list[Rule] = [
        r.model_copy(update={"action": too_much}) if r.name == ADD_SETTLED else r
        for r in strategy.rules
    ]
    over: Strategy = strategy.model_copy(update={"rules": rules})
    assert "누적 비중이 100% 를 넘는다: 3/2" in strategy_problems(over, 206_000)
    assert strategy_problems(strategy, 206_000) == []
    target_sold: Progress = replace(ENTERED, executed={ENTRY: APPROVED, FIRST_TARGET: TODAY})
    breakout: MarketData = data_at("close", price=216_000, close=216_000, volume=1_000_000)
    assert judge_example(breakout, target_sold).orders == []


def test_예시_4_1차_목표_224000_에서_추가분_회수() -> None:
    assert judge_example(data_at("intraday", price=224_000), ADDED).orders == [
        Order(FIRST_TARGET, "sell", 6, "limit", 224_000)
    ]
    assert judge_example(data_at("intraday", price=223_999), ADDED).orders == []


def test_예시_5_2차_목표_226000_233000_분할_정리() -> None:
    """1차 목표 뒤 4주: 226,000원에 절반 2주, 233,000원에 남은 전부."""
    sold_first: dict[str, date] = {**ADDED.executed, FIRST_TARGET: TODAY}
    after_first: Progress = replace(ADDED, executed=sold_first, holding=4, added=0)
    half: CheckResult = judge_example(data_at("intraday", price=226_000), after_first)
    assert half.orders == [Order("2차 목표 226,000원", "sell", 2, "limit", 226_000)]
    sold_half: dict[str, date] = {**sold_first, "2차 목표 226,000원": TODAY}
    after_half: Progress = replace(after_first, executed=sold_half, holding=2)
    last: CheckResult = judge_example(data_at("intraday", price=233_000), after_half)
    assert last.orders == [Order(FINAL_TARGET, "sell", 2, "limit", 233_000)]
    assert judge_example(data_at("intraday", price=225_999), after_first).orders == []
    assert judge_example(data_at("intraday", price=232_999), after_half).orders == []


def test_예시_6_증액_뒤_손절선을_205000으로_상향() -> None:
    assert judge_example(data_at("intraday", price=210_000), ADDED).new_stop_price == 205_000
    assert judge_example(data_at("intraday", price=210_000), ENTERED).new_stop_price is None
    raised: Progress = replace(ADDED, stop_price=205_000)
    sell_all: list[Order] = [Order("손절 종가", "sell", 10, "market", None)]
    assert judge_example(data_at("close", close=204_999), raised).orders == sell_all
    assert judge_example(data_at("close", close=205_000), raised).orders == []


def test_예시_7_청산_검토_정정_공시와_최대주주_지분_변동과_외국인_순매도() -> None:
    corrected: DisclosureRecord = DisclosureRecord(TODAY, "[기재정정]분기보고서", "정기공시", False)
    holder: DisclosureRecord = DisclosureRecord(
        TODAY, "주식등의대량보유상황보고서", "지분공시", True
    )
    first: date = TODAY - timedelta(days=3)
    selling: list[Flow] = [Flow(first + timedelta(days=i), -1_000, 0) for i in range(3)]
    result: CheckResult = judge_example(
        data_at("daily", disclosures=[corrected, holder], flows=selling), ADDED
    )
    assert {
        "청산 검토 정기공시 정정",
        "청산 검토 최대주주 지분 변동",
        "청산 검토 외국인 순매도",
    } <= set(result.notices)
    assert result.orders == []


def test_예시_7_청산_검토_돌파_후_박스_재진입() -> None:
    assert "청산 검토 박스 재진입" in judge_example(data_at("close", close=215_999), ADDED).notices
    assert (
        "청산 검토 박스 재진입"
        not in judge_example(data_at("close", close=215_999), ENTERED).notices
    )
    assert (
        "청산 검토 박스 재진입" not in judge_example(data_at("close", close=216_000), ADDED).notices
    )


def test_예시_8_기간_첫_매수_뒤_20거래일이_지나면_재점검_알림() -> None:
    """첫 매수일 다음 날부터 20거래일이 지난 날(21일째) 알린다."""
    days: list[TossCandle] = candles_with_closes([206_000] * 30)
    on_day_21: Progress = replace(ADDED, executed={ENTRY: days[-20].day})
    on_day_20: Progress = replace(ADDED, executed={ENTRY: days[-19].day})
    assert "기간 재점검" in judge_example(data_at("daily", candles=days), on_day_21).notices
    assert "기간 재점검" not in judge_example(data_at("daily", candles=days), on_day_20).notices


def test_예시_7_청산_검토가_아닌_경우는_알리지_않는다() -> None:
    """정정 없는 정기공시, 승인 전 대량보유 보고, 외국인 순매도 2일."""
    plain: DisclosureRecord = DisclosureRecord(TODAY, "분기보고서", "정기공시", False)
    old: DisclosureRecord = DisclosureRecord(
        APPROVED - timedelta(days=1), "대량보유", "지분공시", True
    )
    first: date = TODAY - timedelta(days=3)
    two_days: list[Flow] = [Flow(first, 1_000, 0)] + [
        Flow(first + timedelta(days=i), -1_000, 0) for i in (1, 2)
    ]
    result: CheckResult = judge_example(
        data_at("daily", disclosures=[plain, old], flows=two_days), ADDED
    )
    review: set[str] = {
        "청산 검토 정기공시 정정",
        "청산 검토 최대주주 지분 변동",
        "청산 검토 외국인 순매도",
    }
    assert review.isdisjoint(result.notices)
