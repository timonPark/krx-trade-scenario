"""종목 자료: 종목코드 하나로 모은 자료. 이름·재무·공시(DART), 현재가·일봉·지표(토스), 수급(네이버).

화면이 칸마다 따로 불러 받는 대로 그리도록 출처마다 경로가 하나다. 토스 칸은 로그인할 때 풀어 둔
토스 키로 부르므로 비밀번호를 묻지 않고, DART·네이버 칸은 로그인만 있으면 된다. 받지 못한 항목은
0 이나 빈 값으로 채우지 않고 missing 에 이유와 함께 적는다.
"""

from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.toss_key import UnlockedToss
from krx_trade_scenario.api.auth import Refusal, require_account, require_session_toss
from krx_trade_scenario.api.stock_code import StockCode
from krx_trade_scenario.broker.toss import FailureReason as TossFailure
from krx_trade_scenario.broker.toss import TossCandle, TossPrice
from krx_trade_scenario.collect import stock_dart
from krx_trade_scenario.collect.dart import DartFailure
from krx_trade_scenario.collect.financials import RECEIVABLES_WITH_OTHERS, Amount
from krx_trade_scenario.collect.indicators import KST
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.naver import Flow, NaverFailure
from krx_trade_scenario.collect.stock import read_daily, read_flows, read_price
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, Period, QuarterReport

router: APIRouter = APIRouter(prefix="/api/stocks")
# 받지 못한 이유: 바깥 서비스의 거절 이유와 자료를 모으며 정한 이유 (collect/missing.py).
MissingReason = (
    TossFailure
    | DartFailure
    | NaverFailure
    | Literal["too_few_candles", "no_report", "not_in_dart", "not_in_report", "no_previous_report"]
)


class StockPrice(BaseModel):
    """현재가(원)와 토스가 그 값을 낸 시각."""

    price: int
    at: datetime


class DailyCandle(BaseModel):
    """끝난 일봉 하나 (한국거래소와 넥스트레이드를 합친 값). 거래대금은 토스가 주지 않는다."""

    day: date
    open: int
    high: int
    low: int
    close: int
    volume: int


class Indicators(BaseModel):
    """끝난 일봉으로 계산한 지표. 계산할 수 없으면 null. RSI·ATR 은 Wilder 방식."""

    ma5: float | None
    ma20: float | None
    ma60: float | None
    ma120: float | None
    rsi14: float | None
    atr14: float | None
    avg_trading_value_20: float | None


class DailyFlow(BaseModel):
    """하루의 외국인·기관 순매수. 한국거래소만의 수량(주)이고, 매수 우위면 양수다."""

    date: date
    foreign_net: int
    institution_net: int


class WonAmount(BaseModel):
    """원 단위. standalone 은 그 분기 3개월, cumulative 는 그해 1월부터.

    매출채권은 둘 다 분기말 잔액이다.
    """

    standalone: int | None
    cumulative: int | None


class Ratio(BaseModel):
    """백분율(%), 소수 둘째 자리."""

    standalone: float | None
    cumulative: float | None


class QuarterFinancials(BaseModel):
    quarter: str
    period: Period
    revenue: WonAmount
    operating_income: WonAmount
    net_income: WonAmount
    receivables: WonAmount
    # 매출채권에 미수금 같은 기타채권이 섞여 있는가 (docs/dart-api.md 4절).
    receivables_include_others: bool
    operating_cash_flow: WonAmount
    operating_margin: Ratio


class Disclosure(BaseModel):
    date: date
    title: str
    kind: str
    # 최대주주 지분 변동에 해당하는 공시 (docs/dart-api.md 6절)
    largest_holder_change: bool


class MissingItem(BaseModel):
    """받지 못한 항목과 이유 (collect/missing.py)."""

    item: str
    reason: MissingReason


class StockName(BaseModel):
    """종목 이름 (DART 회사 목록의 회사 이름)."""

    name: str | None
    missing: list[MissingItem]


class StockPriceData(BaseModel):
    price: StockPrice | None
    missing: list[MissingItem]


class StockDailyData(BaseModel):
    daily: list[DailyCandle]
    indicators: Indicators
    missing: list[MissingItem]


class StockFlowData(BaseModel):
    # 최근 20거래일, 오래된 날부터. 가장 최근 날은 잠정치일 수 있다 (docs/naver-api.md 5절).
    flows: list[DailyFlow]
    missing: list[MissingItem]


class StockDartData(BaseModel):
    # 최근, 직전, 전년 같은 분기 차례. 보고서가 없는 분기는 빠지고 missing 에 있다.
    financials: list[QuarterFinancials]
    # 최근 90일 공시, 최근 것부터.
    disclosures: list[Disclosure]
    missing: list[MissingItem]


def to_missing(items: list[Missing]) -> list[MissingItem]:
    return [MissingItem(item=m.item, reason=m.reason) for m in items]


def to_price(price: TossPrice | None) -> StockPrice | None:
    return None if price is None else StockPrice(price=price.price, at=price.at)


def to_daily(candle: TossCandle) -> DailyCandle:
    return DailyCandle(**asdict(candle))


def to_flow(flow: Flow) -> DailyFlow:
    return DailyFlow(
        date=flow.day, foreign_net=flow.foreign_net, institution_net=flow.institution_net
    )


def to_financials(report: QuarterReport) -> QuarterFinancials:
    def won(name: str) -> WonAmount:
        amount: Amount = report.values[name]
        return WonAmount(standalone=amount.standalone, cumulative=amount.cumulative)

    return QuarterFinancials(
        quarter=report.quarter,
        period=report.period,
        revenue=won("revenue"),
        operating_income=won("operating_income"),
        net_income=won("net_income"),
        receivables=won("receivables"),
        receivables_include_others=report.receivables_account == RECEIVABLES_WITH_OTHERS,
        operating_cash_flow=won("operating_cash_flow"),
        operating_margin=Ratio(standalone=report.margin[0], cumulative=report.margin[1]),
    )


def to_disclosure(record: DisclosureRecord) -> Disclosure:
    return Disclosure(**asdict(record))


LOGIN_REFUSALS: dict[int | str, dict[str, object]] = {
    401: {"model": Refusal},
    403: {"model": Refusal},
    422: {"model": Refusal},
}
TOSS_REFUSALS: dict[int | str, dict[str, object]] = {**LOGIN_REFUSALS, 409: {"model": Refusal}}
LoggedIn = Annotated[Account, Depends(require_account)]
SessionToss = Annotated[UnlockedToss, Depends(require_session_toss)]


def today_in_korea() -> date:
    return datetime.now(KST).date()


@router.get("/{stock_code}/name", responses=LOGIN_REFUSALS)
def read_name(stock_code: StockCode, account: LoggedIn) -> StockName:
    name, missing = stock_dart.read_name(stock_code, today_in_korea())
    return StockName(name=name, missing=to_missing(missing))


@router.get("/{stock_code}/price", responses=TOSS_REFUSALS)
def read_stock_price(stock_code: StockCode, toss: SessionToss) -> StockPriceData:
    price, missing = read_price(toss.key, stock_code)
    return StockPriceData(price=to_price(price), missing=to_missing(missing))


@router.get("/{stock_code}/daily", responses=TOSS_REFUSALS)
def read_stock_daily(stock_code: StockCode, toss: SessionToss) -> StockDailyData:
    candles, values, missing = read_daily(toss.key, stock_code, datetime.now(UTC))
    return StockDailyData(
        daily=[to_daily(candle) for candle in candles],
        indicators=Indicators(**asdict(values)),
        missing=to_missing(missing),
    )


@router.get("/{stock_code}/flows", responses=LOGIN_REFUSALS)
def read_stock_flows(stock_code: StockCode, account: LoggedIn) -> StockFlowData:
    flows, missing = read_flows(stock_code)
    return StockFlowData(flows=[to_flow(flow) for flow in flows], missing=to_missing(missing))


@router.get("/{stock_code}/dart", responses=LOGIN_REFUSALS)
def read_stock_dart(stock_code: StockCode, account: LoggedIn) -> StockDartData:
    reports, records, missing = stock_dart.read_dart(stock_code, today_in_korea())
    return StockDartData(
        financials=[to_financials(report) for report in reports],
        disclosures=[to_disclosure(record) for record in records],
        missing=to_missing(missing),
    )
