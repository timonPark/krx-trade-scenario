"""종목 하나를 과거 자료로 하루씩 다시 돌린다 (에픽 #113, #116).

날마다 진행 중인 전략이 없으면 사도 되는 종목 판정과 기본 안 전략 계산을 하고, 있으면 그날의 일봉을
장 시작 → 장중 → 장 마감 확인점으로 나눠 규칙 판정(strategy/)에 넣고 나온 주문을 체결한다.
판정과 계산은 실제 주문에 쓸 strategy/ 함수를 그대로 쓴다. 미래 자료는 쓰지 않는다:
그날 판정에는 그날 앞의 끝난 일봉·수급·공시, 그날 앞에 접수된 재무만 쓴다.
"""

import bisect
from dataclasses import dataclass, field, replace
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Literal

from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.store import DataKind, FiledReport
from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Quarter, QuarterFigures, ended_quarters
from krx_trade_scenario.collect.missing import DISCLOSURES, FINANCIALS, FLOWS, Missing
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import (
    LATEST_SEARCH_QUARTERS,
    DisclosureRecord,
    QuarterReport,
    quarter_reports,
)
from krx_trade_scenario.strategy.basis import (
    BasisResult,
    BasisSettings,
    BasisValues,
    basis_values,
    build_strategy,
)
from krx_trade_scenario.strategy.conditions import MarketData, Progress
from krx_trade_scenario.strategy.eligibility import Eligibility, judge_eligibility
from krx_trade_scenario.strategy.judge import CheckResult, Order, judge_rules
from krx_trade_scenario.strategy.model import Action, PriceRange, SellAdded, Strategy, Timing
from krx_trade_scenario.strategy.validation import entry_range, rules_of

COMMITTED_AMOUNT: int = 10_000_000
# 토스증권 국내주식 수수료(사고팔 때 각각, 1원 미만 버림)와 매도 세금 (기본 안 4장, #114).
FEE_RATE: Fraction = Fraction(15, 100_000)
SELL_TAX_RATE: Fraction = Fraction(20, 10_000)
EndReason = Literal["sold_out", "data_end"]


@dataclass(frozen=True)
class StockHistory:
    """종목 하나의 과거 자료. 모든 목록은 오래된 것부터. missing 은 모으지 못한 자료다."""

    code: str
    candles: list[TossCandle]
    reports: list[FiledReport]
    disclosures: list[DisclosureRecord]
    flows: list[Flow]
    missing: list[Missing] = field(default_factory=list)


@dataclass(frozen=True)
class Fill:
    day: date
    rule: str
    side: Literal["buy", "sell"]
    quantity: int
    price: int


@dataclass(frozen=True)
class Trade:
    """전략 하나의 결과. profit 은 비용(수수료·세금)을 뺀 손익(원)이다.

    순위 값(기본 안 5.1): entry_distance 는 전날 종가에서 진입 범위까지의 거리 ÷ 변동 폭(안이면 0),
    reward_risk 는 손익비, planned_loss 는 세 경우 가운데 가장 큰 계획 손실(투입 금액에 대한 비율).
    """

    code: str
    started: date
    ended: date
    end_reason: EndReason
    fills: list[Fill]
    costs: int
    profit: int
    committed_amount: int
    entry_distance: float
    reward_risk: float
    planned_loss: float

    @property
    def profit_ratio(self) -> float:
        """투입 금액에 대한 손익."""
        return self.profit / self.committed_amount


@dataclass(frozen=True)
class ReplaySettings:
    """기본 안 설정, 거래마다 투입 금액, 판정 첫날(None 이면 일봉 첫날부터).

    last_start_day 부터는 새 전략을 쓰지 않고, 아직 사지 않은 전략은 그날 끝낸다. 산 전략은
    끝날 때까지 돈다 (앞 구간에서 시작한 거래는 앞 구간 성과로 센다, 에픽 #113).
    """

    basis: BasisSettings = BasisSettings()
    committed_amount: int = COMMITTED_AMOUNT
    first_day: date | None = None
    last_start_day: date | None = None


@dataclass(frozen=True)
class Running:
    """진행 중인 전략과 그 상태."""

    strategy: Strategy
    basis: BasisResult
    progress: Progress
    approved_index: int
    previous_close: int
    committed_amount: int
    fills: list[Fill] = field(default_factory=list)
    ended: bool = False


def not_collected(root: Path, code: str) -> list[Missing]:
    """모으지 못한 공시·수급. 재무가 없으면 그날의 재무 고르기가 no_report 를 붙인다."""
    items: dict[DataKind, str] = {"disclosures": DISCLOSURES, "flows": FLOWS}
    return [
        Missing(item, "not_collected")
        for kind, item in items.items()
        if not store.has_data(root, code, kind)
    ]


def load_history(root: Path, code: str) -> StockHistory:
    """캐시 폴더의 과거 자료. 일봉은 있어야 하고, 나머지는 없으면 빈 목록이다."""
    reports: list[FiledReport] = (
        store.read_financials(root, code) if store.has_data(root, code, "financials") else []
    )
    disclosures: list[DisclosureRecord] = (
        store.read_disclosures(root, code) if store.has_data(root, code, "disclosures") else []
    )
    flows: list[Flow] = store.read_flows(root, code) if store.has_data(root, code, "flows") else []
    return StockHistory(
        code=code,
        candles=store.read_candles(root, code),
        reports=reports,
        disclosures=sorted(disclosures, key=lambda d: d.date),
        flows=flows,
        missing=not_collected(root, code),
    )


def market_on(history: StockHistory, index: int) -> MarketData:
    """일봉 차례 index 인 날의 판정 자료 (가격은 비워 둔다). 그날 앞의 것만 담는다."""
    day: date = history.candles[index].day
    reports, report_missing = reports_on(history.reports, day)
    return MarketData(
        timings=frozenset(),
        today=day,
        price=None,
        close=None,
        volume=None,
        candles=history.candles[:index],
        reports=reports,
        disclosures=[d for d in history.disclosures if d.date < day],
        flows=history.flows[: bisect.bisect_left([f.day for f in history.flows], day)],
        missing=history.missing + report_missing,
    )


def quarter_of(label: str) -> Quarter:
    return Quarter(int(label[:4]), int(label[5:]))


def reports_on(filed: list[FiledReport], day: date) -> tuple[list[QuarterReport], list[Missing]]:
    """그날 앞에 접수된 분기 재무의 최근·직전·전년 같은 분기. 접수일 당일에는 쓰지 않는다.

    최근 분기는 그날 전에 끝난 분기 넷 가운데 접수된 가장 최근 것이다 (실시간 수집과 같은 규칙).
    """
    known: dict[Quarter, QuarterFigures] = {
        quarter_of(r.quarter): r.figures for r in filed if r.filed_on < day
    }
    recent: list[Quarter] = ended_quarters(day, LATEST_SEARCH_QUARTERS)
    latest: Quarter | None = next((q for q in recent if q in known), None)
    if latest is None:
        return [], [Missing(FINANCIALS, "no_report")]
    return quarter_reports(known, latest)


def entry_distance(strategy: Strategy, close: int, atr: float) -> float:
    """전날 종가에서 진입 범위까지의 거리 ÷ 변동 폭. 범위 안이면 0 (기본 안 5.1 의 1번)."""
    found: PriceRange | None = entry_range(strategy)
    if found is None or atr <= 0:
        return 0.0
    gap: int = max(found.low - close, close - found.high, 0)
    return gap / atr


def start_strategy(
    history: StockHistory, index: int, market: MarketData, settings: ReplaySettings
) -> Running | None:
    """사도 되는 종목인 날(step 이 거른다), 그날 끝난 일봉으로 기본 안 전략을 쓴다.

    쓸 수 없으면 None.
    """
    values: BasisValues | str = basis_values(market.candles, settings.basis.high_days)
    if isinstance(values, str):
        return None
    previous: int = market.candles[-1].close
    result: BasisResult = build_strategy(history.code, values, previous, settings.basis)
    if result.strategy is None:
        return None
    progress: Progress = Progress({}, 0, 0, 0, result.strategy.initial_stop, market.today, 0)
    return Running(result.strategy, result, progress, index, previous, settings.committed_amount)


def check_points(running: Running, candle: TossCandle) -> list[tuple[Timing, int]]:
    """하루의 확인점: 장 시작(시가), 장중(시가 → 저가 → 고가), 장 마감(종가).

    아직 사지 않았으면 진입 확인점을 더한다 (entry_points). 실행된 뒤에는 넣지 않아,
    손절이 그날 저가보다 비싸게 체결되지 않는다.
    """
    entered: bool = any(
        r.name in running.progress.executed for r in rules_of(running.strategy, "entry")
    )
    middle: list[int] = [candle.low, candle.high]
    if not entered:
        middle = entry_points(running.strategy, candle)
    intraday: list[tuple[Timing, int]] = [("intraday", p) for p in [candle.open, *middle]]
    return [("open", candle.open), *intraday, ("close", candle.close)]


def entry_points(strategy: Strategy, candle: TossCandle) -> list[int]:
    """사기 전의 장중 확인점 (시가 뒤). 범위와 겹치면 그날 거래된 범위 안의 가장 비싼 값을 저가보다
    먼저 둔다: 가장 비싸게 사고 저가까지 빠진 것으로 본다 (에픽 #113 의 진입 체결가).
    시가가 범위 위였으면 값이 내려와 산 날이라, 고가는 산 뒤가 아니라고 보고 넣지 않는다.
    """
    found: PriceRange | None = entry_range(strategy)
    if found is None or candle.low > found.high or candle.high < found.low:
        return [candle.low, candle.high]
    top: int = min(candle.high, found.high)
    came_down: bool = candle.open > found.high
    return [top, candle.low] if came_down else [top, candle.low, candle.high]


def point_market(market: MarketData, timing: Timing, price: int, candle: TossCandle) -> MarketData:
    """확인점의 판정 자료. 장 마감에는 종가와 그날 거래량을 넣는다."""
    closing: bool = timing == "close"
    return replace(
        market,
        timings=frozenset({timing}),
        price=price,
        close=candle.close if closing else None,
        volume=candle.volume if closing else None,
    )


def fill_of(order: Order, day: date, point_price: int) -> Fill:
    """지정가는 주문 가격, 시장가는 확인점의 가격에 전량 체결로 본다."""
    price: int = order.price if order.price is not None else point_price
    return Fill(day, order.rule, order.side, order.quantity, price)


def progressed(progress: Progress, fill: Fill, strategy: Strategy) -> Progress:
    """체결 하나를 진행 상태에 넣는다. 증액은 증액분에 더하고, 매도는 증액분부터 줄인다."""
    role: str = next(r.role for r in strategy.rules if r.name == fill.rule)
    if fill.side == "buy":
        added: int = progress.added + (fill.quantity if role == "add" else 0)
        bought: int = progress.bought + fill.quantity * fill.price
        return replace(
            progress, bought=bought, holding=progress.holding + fill.quantity, added=added
        )
    holding: int = progress.holding - fill.quantity
    action: Action = next(r.action for r in strategy.rules if r.name == fill.rule)
    added = 0 if isinstance(action, SellAdded) else min(progress.added, holding)
    return replace(progress, holding=holding, added=added)


def executed_names(result: CheckResult) -> list[str]:
    """이번 확인에서 실행된 규칙: 충족했고 행동을 막은 이유가 없는 것."""
    return [o.name for o in result.rules if o.verdict and o.verdict.outcome == "met" and not o.note]


def apply_check(running: Running, result: CheckResult, day: date, price: int) -> Running:
    """판정 결과를 반영한다: 체결, 실행된 규칙, 손절 가격, 전략 중단."""
    progress: Progress = running.progress
    fills: list[Fill] = [fill_of(order, day, price) for order in result.orders]
    for fill in fills:
        progress = progressed(progress, fill, running.strategy)
    executed: dict[str, date] = {**progress.executed, **dict.fromkeys(executed_names(result), day)}
    stop: int = max(progress.stop_price, result.new_stop_price or 0)
    progress = replace(progress, executed=executed, stop_price=stop)
    sold_out: bool = progress.bought > 0 and progress.holding == 0
    ended: bool = sold_out or result.stop_reason is not None
    return replace(running, progress=progress, fills=running.fills + fills, ended=ended)


def run_day(running: Running, market: MarketData, candle: TossCandle) -> Running:
    """그날의 확인점을 차례로 판정하고 체결한다. 전략이 끝나면 그 자리에서 멈춘다."""
    for timing, price in check_points(running, candle):
        at: MarketData = point_market(market, timing, price, candle)
        result: CheckResult = judge_rules(
            running.strategy, at, running.progress, running.committed_amount
        )
        running = apply_check(running, result, candle.day, price)
        if running.ended:
            break
    return running


def amount_of(fills: list[Fill], side: Literal["buy", "sell"]) -> int:
    """그쪽(매수·매도) 체결 금액의 합 (원)."""
    return sum(f.quantity * f.price for f in fills if f.side == side)


def costs_of(fills: list[Fill]) -> int:
    """수수료(사고팔 때 각각)와 매도 세금. 체결마다 1원 미만 버림."""
    total: int = 0
    for fill in fills:
        amount: int = fill.quantity * fill.price
        total += int(amount * FEE_RATE)
        total += int(amount * SELL_TAX_RATE) if fill.side == "sell" else 0
    return total


def trade_of(running: Running, ended: date, reason: EndReason, code: str) -> Trade:
    """끝난 전략을 거래 하나로. 손익 = 판 돈 − 산 돈 − 비용."""
    sold: int = amount_of(running.fills, "sell")
    costs: int = costs_of(running.fills)
    return Trade(
        code=code,
        started=running.progress.approved_on,
        ended=ended,
        end_reason=reason,
        fills=running.fills,
        costs=costs,
        profit=sold - amount_of(running.fills, "buy") - costs,
        committed_amount=running.committed_amount,
        entry_distance=entry_distance(
            running.strategy, running.previous_close, running.basis.values.atr
        ),
        reward_risk=running.basis.reward_risk,
        planned_loss=planned_loss_of(running),
    )


def planned_loss_of(running: Running) -> float:
    """증액이 있는 전략은 세 경우 가운데 가장 큰 계획 손실, 없으면 첫 매수만의 계획 손실."""
    losses: tuple[float, float, float] = running.basis.planned_losses
    has_adds: bool = bool(rules_of(running.strategy, "add"))
    return max(losses) if has_adds else losses[0]


def closed_at_data_end(running: Running, last: TossCandle, code: str) -> Trade | None:
    """일봉이 끝났을 때 보유가 남았으면 마지막 종가에 판 것으로 정리하고 "자료 끝"을 붙인다."""
    if running.progress.holding == 0:
        return None
    sell: Fill = Fill(last.day, "자료 끝", "sell", running.progress.holding, last.close)
    return trade_of(replace(running, fills=running.fills + [sell]), last.day, "data_end", code)


def day_indexes(history: StockHistory, first_day: date | None) -> range:
    days: list[date] = [c.day for c in history.candles]
    start: int = bisect.bisect_left(days, first_day) if first_day else 0
    return range(start, len(days))


def screen_stock(history: StockHistory, first_day: date | None) -> list[Eligibility | None]:
    """날마다의 사도 되는 종목 판정 (판정 첫날 앞은 None). 설정과 상관없어 종목마다 한 번만 한다."""
    judged: list[Eligibility | None] = [None] * len(history.candles)
    for index in day_indexes(history, first_day):
        judged[index] = judge_eligibility(market_on(history, index))
    return judged


def eligible_flags(judged: list[Eligibility | None]) -> list[bool]:
    return [j is not None and j.eligible for j in judged]


def step(
    history: StockHistory,
    index: int,
    running: Running | None,
    settings: ReplaySettings,
    eligible: list[bool],
) -> Running | None:
    """하루. 진행 중인 전략이 없으면 사도 되는 종목인 날 새로 쓰고,
    있으면(새로 쓴 것도) 그날을 돌린다.
    """
    day: date = history.candles[index].day
    stopped: bool = settings.last_start_day is not None and day >= settings.last_start_day
    if stopped and (running is None or not running.fills):
        return None
    if running is None and not eligible[index]:
        return None
    market: MarketData = market_on(history, index)
    running = running or start_strategy(history, index, market, settings)
    if running is None:
        return None
    since: int = index - running.approved_index
    running = replace(running, progress=replace(running.progress, days_since_approval=since))
    return run_day(running, market, history.candles[index])


def replay_stock(
    history: StockHistory,
    settings: ReplaySettings = ReplaySettings(),
    eligible: list[bool] | None = None,
) -> list[Trade]:
    """종목 하나를 하루씩 다시 돌려 거래 목록을 돌려준다. 한 번에 전략은 하나다.

    eligible 은 screen_stock 의 날마다 판정이다. 여러 설정을 돌릴 때 한 번만 계산해 넘긴다.
    """
    flags: list[bool] = eligible or eligible_flags(screen_stock(history, settings.first_day))
    trades: list[Trade] = []
    running: Running | None = None
    for index in day_indexes(history, settings.first_day):
        running = step(history, index, running, settings, flags)
        if running is not None and running.ended:
            if running.fills:
                trades.append(
                    trade_of(running, history.candles[index].day, "sold_out", history.code)
                )
            running = None
    last: Trade | None = (
        closed_at_data_end(running, history.candles[-1], history.code) if running else None
    )
    return trades + ([last] if last else [])
