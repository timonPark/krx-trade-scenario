"""종목 하나를 하루씩 다시 돌리기 (#116).

기본 안 본보기 값(20일 평균 206,500, 변동 폭 3,000, 고점 216,000)의 전략: 진입 205,000~208,000,
손절 202,000, 장중 급락 199,000, 목표 224,000·227,000·232,500.
"""

from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.replay import (
    Fill,
    ReplaySettings,
    Running,
    StockHistory,
    Trade,
    closed_at_data_end,
    costs_of,
    eligible_flags,
    entry_distance,
    load_history,
    market_on,
    progressed,
    replay_stock,
    reports_on,
    run_day,
    screen_stock,
    step,
    trade_of,
)
from krx_trade_scenario.backtest.store import FiledReport
from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount, QuarterFigures
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord
from krx_trade_scenario.strategy.basis import (
    BasisPrices,
    BasisResult,
    BasisSettings,
    build_strategy,
)
from krx_trade_scenario.strategy.conditions import MarketData, Progress
from krx_trade_scenario.strategy.model import Strategy
from tests.test_strategy_basis_scenario import VALUES
from tests.test_strategy_conditions import BASE, TODAY
from tests.test_strategy_eligibility import RISING

COMMITTED: int = 10_000_000
APPROVED: date = date(2026, 12, 1)
START: Progress = Progress({}, 0, 0, 0, 202_000, APPROVED, 0)
# 진입 16주(206,000원 = 3,296,000원) 뒤.
ENTERED: Progress = replace(START, executed={"진입": APPROVED}, bought=3_296_000, holding=16)
MARKET: MarketData = replace(BASE, today=TODAY)
WITH_ADDS: BasisSettings = BasisSettings()


def running_with(progress: Progress = START, settings: BasisSettings = WITH_ADDS) -> Running:
    result: BasisResult = build_strategy("068270", VALUES, 206_000, settings)
    assert result.strategy is not None
    return Running(result.strategy, result, progress, 0, 206_000, COMMITTED)


def day(open_: int, high: int, low: int, close: int, volume: int = 500_000) -> TossCandle:
    return TossCandle(TODAY, open_, high, low, close, volume)


def test_시가가_진입_범위_안이면_시가에_3분의_1을_산다() -> None:
    """10,000,000 × 1/3 ÷ 206,000 = 16.2 → 16주."""
    done: Running = run_day(running_with(), MARKET, day(206_000, 207_000, 205_500, 206_500))
    assert done.fills == [Fill(TODAY, "진입", "buy", 16, 206_000)]


def test_범위를_지나간_날은_진입_상단에_산다() -> None:
    done: Running = run_day(running_with(), MARKET, day(210_000, 211_000, 204_000, 209_000))
    assert done.fills == [Fill(TODAY, "진입", "buy", 16, 208_000)]


def test_범위와_겹치지_않은_날은_사지_않는다() -> None:
    done: Running = run_day(running_with(), MARKET, day(212_000, 214_000, 209_000, 213_000))
    assert done.fills == []


def test_같은_날_손절가와_목표가가_모두_닿으면_손절로_판다() -> None:
    done: Running = run_day(running_with(ENTERED), MARKET, day(210_000, 233_000, 198_000, 220_000))
    assert done.fills == [Fill(TODAY, "손절 장중 급락", "sell", 16, 198_000)]
    assert done.ended


def test_시가가_손절가_아래면_시가로_손절한다() -> None:
    done: Running = run_day(running_with(ENTERED), MARKET, day(201_000, 203_000, 200_000, 202_500))
    assert done.fills == [Fill(TODAY, "손절 시가", "sell", 16, 201_000)]


def test_증액을_끄면_증액_주문이_나오지_않는다() -> None:
    """고점 216,000 초과 종가와 거래량 1,050,000 이상: 증액 75% 의 조건."""
    breakout: TossCandle = day(214_000, 217_000, 213_000, 216_500, 1_100_000)
    with_adds: Running = run_day(running_with(ENTERED), MARKET, breakout)
    without: Running = run_day(running_with(ENTERED, BasisSettings(adds=False)), MARKET, breakout)
    assert [f.rule for f in with_adds.fills] == ["증액 75%"]
    assert without.fills == []
    assert all(r.role != "add" for r in without.strategy.rules)


def test_기본값_설정의_전략은_기본_안_본보기_가격과_같다() -> None:
    """#103 셀트리온 가정 값: 진입 205,000~208,000, 손절 202,000, 목표 224,000·227,000·232,500."""
    result: BasisResult = build_strategy("068270", VALUES, 206_000, BasisSettings())
    prices: BasisPrices = result.prices
    assert (prices.entry_low, prices.entry_high, prices.stop) == (205_000, 208_000, 202_000)
    assert prices.targets == (224_000, 227_000, 232_500)


def filed(quarter: str, filed_on: date) -> FiledReport:
    figures: QuarterFigures = QuarterFigures({"operating_income": Amount(10, 10)}, (5.0, 5.0), [])
    return FiledReport(quarter, filed_on, figures)


CASH: dict[str, Amount] = {
    "revenue": Amount(1000, 1000),
    "receivables": Amount(100, 100),
    "operating_cash_flow": Amount(90, 90),
    "operating_income": Amount(120, 120),
}
# 최근(2026Q3)·직전·전년 같은 분기 모두 흑자이고 이익의 현금 전환이 나빠지지 않은 재무.
GOOD_FILED: list[FiledReport] = [
    FiledReport(q, date(2026, 11, 14), QuarterFigures(CASH, (12.0, 12.0), []))
    for q in ("2025Q3", "2026Q2", "2026Q3")
]


def test_분기_보고서는_접수일_다음_날부터_쓴다() -> None:
    reports: list[FiledReport] = [filed("2026Q3", date(2026, 11, 14))]
    assert reports_on(reports, date(2026, 11, 13)) == ([], [Missing("financials", "no_report")])
    assert reports_on(reports, date(2026, 11, 14))[0] == []
    assert [r.quarter for r in reports_on(reports, date(2026, 11, 15))[0]] == ["2026Q3"]


def test_진행_중인_전략이_있으면_새_전략을_쓰지_않는다() -> None:
    """사도 되는 종목인 날에도 진행 중인 전략이 있으면 그 전략으로 그날을 돌린다."""
    history: StockHistory = rising_then_flat_history()
    today: int = len(RISING)
    flags: list[bool] = eligible_flags(screen_stock(history, None))
    fresh: Running | None = step(history, today, None, ReplaySettings(), flags)
    assert fresh is not None and fresh.approved_index == today
    going: Running = replace(running_with(), approved_index=today - 3)
    after: Running | None = step(history, today, going, ReplaySettings(), flags)
    assert after is not None and after.strategy == going.strategy
    assert after.approved_index == today - 3


def test_넘겨받은_판정이_사면_안_되는_날이면_새_전략을_쓰지_않는다() -> None:
    """여러 설정이 판정을 한 번만 계산해 나눠 쓴다: 넘긴 판정을 그대로 따른다."""
    history: StockHistory = rising_then_flat_history()
    flags: list[bool] = eligible_flags(screen_stock(history, None))
    assert any(flags) and replay_stock(history, ReplaySettings(), flags)
    assert replay_stock(history, ReplaySettings(), [False] * len(flags)) == []


def test_일봉이_끊기면_마지막_종가로_정리하고_자료_끝을_붙인다() -> None:
    held: Running = replace(
        running_with(ENTERED), fills=[Fill(APPROVED, "진입", "buy", 16, 206_000)]
    )
    last: TossCandle = day(205_000, 206_000, 204_000, 205_500)
    trade: Trade | None = closed_at_data_end(held, last, "068270")
    assert trade is not None and trade.end_reason == "data_end"
    assert trade.fills[-1] == Fill(TODAY, "자료 끝", "sell", 16, 205_500)


def test_거래_하나의_손익은_비용을_뺀다() -> None:
    """매수 3,296,000 수수료 494, 매도 3,584,000 수수료 537·세금 7,168 → 3,584,000 − 3,296,000
    − 8,199 = 279,801."""
    fills: list[Fill] = [
        Fill(APPROVED, "진입", "buy", 16, 206_000),
        Fill(TODAY, "3차 목표", "sell", 16, 224_000),
    ]
    assert costs_of(fills) == 8_199
    trade: Trade = trade_of(
        replace(running_with(ENTERED), fills=fills), TODAY, "sold_out", "068270"
    )
    assert trade.profit == 279_801
    assert trade.profit_ratio == 279_801 / COMMITTED


def test_그날_판정에는_그날_앞의_일봉_공시_수급만_쓴다() -> None:
    before: date = date(2026, 12, 14)
    after: date = date(2026, 12, 16)
    candles: list[TossCandle] = [TossCandle(d, 1, 1, 1, 1, 1) for d in (before, TODAY, after)]
    disclosures: list[DisclosureRecord] = [
        DisclosureRecord(d, "공시", "정기공시", False) for d in (before, TODAY, after)
    ]
    flows: list[Flow] = [Flow(d, -1, -1) for d in (before, TODAY, after)]
    history: StockHistory = StockHistory("068270", candles, [], disclosures, flows)
    market: MarketData = market_on(history, 1)
    assert [c.day for c in market.candles] == [before]
    assert [d.date for d in market.disclosures] == [before]
    assert [f.day for f in market.flows] == [before]


def rising_then_flat_history() -> StockHistory:
    """150일 오른 뒤(사도 되는 종목, 진입 163,900~164,000) 진입 범위 안에서 22일 옆걸음."""
    flat: list[TossCandle] = [
        TossCandle(TODAY + timedelta(days=i), 163_950, 164_100, 163_850, 164_000, 500_000)
        for i in range(22)
    ]
    candles: list[TossCandle] = RISING + flat
    flows: list[Flow] = [Flow(c.day, 1_000, 1_000) for c in candles]
    return StockHistory("068270", candles, GOOD_FILED, [], flows)


def test_사도_되는_종목에_전략을_쓰고_21일째_기간_매도로_거래_하나를_남긴다() -> None:
    """10,000,000 × 1/3 ÷ 163,950 = 20.3 → 20주. 첫 매수일을 1일째로 센 21일째 장 시작에 판다."""
    history: StockHistory = rising_then_flat_history()
    trades: list[Trade] = replay_stock(history, ReplaySettings(first_day=TODAY))
    sell_day: date = TODAY + timedelta(days=20)
    assert len(trades) == 1
    assert trades[0].started == TODAY and trades[0].end_reason == "sold_out"
    assert trades[0].fills == [
        Fill(TODAY, "진입", "buy", 20, 163_950),
        Fill(sell_day, "기간 매도", "sell", 20, 163_950),
    ]


def test_산_뒤에는_장중_급락_손절이_그날_저가에_체결된다() -> None:
    """손절선을 213,000 으로 올린 뒤의 장중 급락선은 210,000 이라 진입 상단(208,000)보다 높다."""
    raised: Progress = replace(ENTERED, stop_price=213_000)
    done: Running = run_day(running_with(raised), MARKET, day(214_000, 214_000, 190_000, 200_000))
    assert done.fills == [Fill(TODAY, "손절 장중 급락", "sell", 16, 190_000)]


def test_위에서_내려와_산_날은_그날_고가로_목표_매도를_하지_않는다() -> None:
    done: Running = run_day(running_with(), MARKET, day(226_000, 228_000, 206_000, 210_000))
    assert done.fills == [Fill(TODAY, "진입", "buy", 16, 208_000)]


def test_고가가_진입_상단보다_낮으면_그날_고가에_산다() -> None:
    """3,333,333 ÷ 206,500 = 16.1 → 16주."""
    done: Running = run_day(running_with(), MARKET, day(204_000, 206_500, 203_000, 205_000))
    assert done.fills == [Fill(TODAY, "진입", "buy", 16, 206_500)]


def test_증액이_없는_전략의_계획_손실은_첫_매수만이다() -> None:
    def trade_with(settings: BasisSettings) -> Trade:
        going: Running = running_with(ENTERED, settings)
        losses: BasisResult = replace(going.basis, planned_losses=(0.01, 0.005, 0.02))
        held: Running = replace(
            going, basis=losses, fills=[Fill(APPROVED, "진입", "buy", 16, 206_000)]
        )
        return trade_of(held, TODAY, "sold_out", "068270")

    assert trade_with(BasisSettings(adds=False)).planned_loss == 0.01
    assert trade_with(WITH_ADDS).planned_loss == 0.02


def test_진입_범위까지의_거리는_변동_폭에_대한_배수다() -> None:
    strategy: Strategy = running_with().strategy
    assert entry_distance(strategy, 206_000, 3_000) == 0.0
    assert entry_distance(strategy, 210_000, 3_000) == 2_000 / 3_000
    assert entry_distance(strategy, 200_000, 3_000) == 5_000 / 3_000


def test_증액분은_1차_목표에서_모두_판다() -> None:
    strategy: Strategy = running_with().strategy
    added: Progress = progressed(ENTERED, Fill(TODAY, "증액 75%", "buy", 6, 216_500), strategy)
    assert (added.holding, added.added) == (22, 6)
    sold: Progress = progressed(added, Fill(TODAY, "1차 목표", "sell", 6, 224_000), strategy)
    assert (sold.holding, sold.added) == (16, 0)


def test_모으지_못한_공시와_수급은_받지_못한_항목이다(tmp_path: Path) -> None:
    store.write_data(tmp_path, "068270", "candles", [day(1, 1, 1, 1)])
    history: StockHistory = load_history(tmp_path, "068270")
    assert history.missing == [
        Missing("disclosures", "not_collected"),
        Missing("flows", "not_collected"),
    ]
    assert history.reports == [] and len(history.candles) == 1


def test_나누는_날부터는_새_전략을_쓰지_않고_앞에서_시작한_것은_끝까지_돈다() -> None:
    history: StockHistory = rising_then_flat_history()
    from_today: ReplaySettings = ReplaySettings(first_day=TODAY, last_start_day=TODAY)
    from_tomorrow: ReplaySettings = replace(from_today, last_start_day=TODAY + timedelta(days=1))
    assert replay_stock(history, from_today) == []
    finished: list[Trade] = replay_stock(history, from_tomorrow)
    assert len(finished) == 1 and finished[0].ended == TODAY + timedelta(days=20)


def test_나누는_날까지_사지_못한_전략은_그날_끝낸다() -> None:
    """나누는 날 하루 전에 승인되고(그날 범위 밖) 나누는 날에 범위 안으로 와도 사지 않는다."""
    history: StockHistory = rising_then_flat_history()
    far: TossCandle = TossCandle(TODAY, 170_000, 170_100, 169_900, 170_000, 500_000)
    shifted: StockHistory = replace(
        history, candles=[*RISING, far, *history.candles[len(RISING) + 1 :]]
    )
    split: ReplaySettings = ReplaySettings(
        first_day=TODAY, last_start_day=TODAY + timedelta(days=1)
    )
    assert replay_stock(shifted, split) == []
