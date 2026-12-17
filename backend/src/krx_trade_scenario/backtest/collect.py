"""5년치 과거 자료 모으기 (#115, docs/strategy/strategy-basis-v2.md 4장).

차례: 종목 목록(네이버) → 일봉(토스, 거래대금으로 거르기) → 재무·공시(DART) → 수급(네이버).
종목 × 자료 종류마다 끝까지 받으면 캐시 파일을 쓰고(store.py), 파일이 있으면 다시 부르지 않는다.
한 종목이 실패해도 나머지를 받고, 받지 못한 것은 failures.json 에 남긴다. DART 가 요청 제한(020)에
걸리면 그 실행의 DART 받기만 멈춘다: 다음에 다시 돌리면 이어진다.

판정 첫날은 오늘의 5년 전이다. 그날에도 판정할 수 있게 일봉은 그 300일 전(약 200거래일, 120일
평균과 ATR), 수급과 공시는 40일 전(20거래일), 재무는 그 전해 1분기(전년 같은 분기와 그 앞 분기)부터
받는다. 토스 주문 API 는 부르지 않는다.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from krx_trade_scenario.accounts.toss_key import TossKey
from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.store import DataKind, Failure, FiledReport, StockEntry
from krx_trade_scenario.broker.toss import (
    TossCandle,
    TossCandlePage,
    TossRefused,
    fetch_daily_candle_page,
)
from krx_trade_scenario.collect.dart import Corp, DartRefused, corp_of
from krx_trade_scenario.collect.financials import (
    Quarter,
    QuarterFigures,
    Row,
    ended_quarters,
    quarter_figures,
)
from krx_trade_scenario.collect.indicators import average_trading_value, closed_candles
from krx_trade_scenario.collect.naver import (
    Flow,
    ListedStock,
    NaverRefused,
    fetch_flows,
    fetch_listed_stocks,
)
from krx_trade_scenario.collect.stock_dart import DisclosureRecord, ReportBook, read_disclosures
from krx_trade_scenario.config import Settings, get_settings
from krx_trade_scenario.outbound import keep_gap

YEARS: int = 5
CANDLE_LEAD_DAYS: int = 300
FLOW_LEAD_DAYS: int = 40
FLOW_PAGE_SIZE: int = 60
# 기본 안 4장: 최근 20거래일 평균 거래대금 10억 원 이상.
MIN_TRADING_VALUE: int = 1_000_000_000
TRADING_VALUE_DAYS: int = 20
MARKETS: tuple[str, ...] = ("KOSPI", "KOSDAQ")
SPAC_WORDS: tuple[str, ...] = ("스팩", "기업인수목적")
# 이 이유면 어느 종목이든 같으므로 그 출처 받기를 멈춘다.
FATAL_TOSS: frozenset[str] = frozenset({"invalid_key", "ip_not_allowed"})
FATAL_DART: frozenset[str] = frozenset({"no_dart_key", "dart_key_refused", "dart_limit"})


@dataclass(frozen=True)
class Gaps:
    """서비스마다 호출 사이의 최소 간격(초). 토스 시세 초당 15회, DART·네이버는 조심해서."""

    toss: float = 1 / 15
    dart: float = 0.2
    naver: float = 0.3


@dataclass(frozen=True)
class Period:
    """판정 첫날과, 그날 판정에 필요한 앞 자료의 시작."""

    today: date
    first_day: date

    @property
    def candles_from(self) -> date:
        return self.first_day - timedelta(days=CANDLE_LEAD_DAYS)

    @property
    def flows_from(self) -> date:
        return self.first_day - timedelta(days=FLOW_LEAD_DAYS)

    @property
    def first_quarter(self) -> Quarter:
        """판정 첫날의 최근 분기(늦어도 두 분기 전)의 전년 같은 분기, 그 앞 분기 (단독 계산용)."""
        return ended_quarters(self.first_day, 2)[-1].year_ago().previous()


@dataclass
class Run:
    """한 번의 모으기. 실패는 failures 에 쌓는다."""

    key: TossKey
    now: datetime
    period: Period
    root: Path
    log: Callable[[str], None]
    failures: list[Failure] = field(default_factory=list)

    def fail(self, stock: ListedStock | StockEntry, item: str, reason: str) -> None:
        self.failures.append(Failure(stock.code, stock.name, item, reason))
        self.log(f"  {stock.code} {stock.name}: {item} 받지 못함 ({reason})")


class CollectAborted(Exception):
    """더 받을 수 없다 (종목 목록을 받지 못함, 토스 키 거부 등). 메시지를 사용자에게 보여 준다."""


@dataclass(frozen=True)
class Summary:
    stocks: int
    failures: int


def period_for(today: date) -> Period:
    """판정 첫날은 5년 전 같은 날 (2월 29일이면 28일)."""
    try:
        first_day: date = today.replace(year=today.year - YEARS)
    except ValueError:
        first_day = today.replace(year=today.year - YEARS, day=28)
    return Period(today, first_day)


def period_kept_in(root: Path, today: date) -> Period:
    """처음 모은 날의 판정 첫날을 period.json 에 두고 다시 쓴다.

    날을 넘겨 이어 받아도 기간이 같다.
    """
    path: Path = root / "period.json"
    if path.is_file():
        return Period(today, date.fromisoformat(store.read_json(path)["first_day"]))
    period: Period = period_for(today)
    store.write_json_atomically(path, {"first_day": period.first_day})
    return period


def pace_services(gaps: Gaps) -> None:
    settings: Settings = get_settings()
    keep_gap(settings.toss_base_url, gaps.toss)
    keep_gap(settings.dart_base_url, gaps.dart)
    keep_gap(settings.naver_base_url, gaps.naver)


def is_target(stock: ListedStock) -> bool:
    """보통주·우선주: ETF·ETN 이 아니고 스팩이 아닌 종목 (docs/naver-api.md 8절)."""
    return stock.end_type == "stock" and not any(word in stock.name for word in SPAC_WORDS)


def list_candidates() -> list[ListedStock]:
    """지금 상장된 보통주·우선주. 받지 못하면 CollectAborted."""
    try:
        listed: list[ListedStock] = [s for m in MARKETS for s in fetch_listed_stocks(m)]
    except NaverRefused as error:
        raise CollectAborted(f"종목 목록을 받지 못했습니다 ({error.reason}).") from None
    unique: dict[str, ListedStock] = {s.code: s for s in reversed(listed) if is_target(s)}
    return list(reversed(unique.values()))


def fetch_older_candles(
    run: Run, code: str, candles: list[TossCandle], before: str | None
) -> list[TossCandle]:
    """nextBefore 를 따라 candles_from 앞까지 이어 받는다. 이미 있는 날은 버린다.

    더 옛날이 하나도 오지 않았는데 nextBefore 가 남아 있으면 TossRefused("unreachable").
    """
    while before and candles and candles[0].day > run.period.candles_from:
        page: TossCandlePage = fetch_daily_candle_page(run.key, code, before)
        older: list[TossCandle] = [c for c in page.candles if c.day < candles[0].day]
        if not older:
            raise TossRefused("unreachable")
        candles = older + candles
        before = page.next_before
    return candles


def trading_value_of(candles: list[TossCandle]) -> float | None:
    return average_trading_value(candles, TRADING_VALUE_DAYS)


def entry_from_cache(run: Run, stock: ListedStock) -> StockEntry:
    value: float | None = trading_value_of(store.read_candles(run.root, stock.code))
    return StockEntry(stock.code, stock.name, value or 0.0)


def fetch_candles_if_liquid(run: Run, stock: ListedStock) -> StockEntry | None:
    """첫 쪽으로 거래대금을 재고, 10억 이상이면 나머지를 받아 쓴다. 미달이면 None."""
    first: TossCandlePage = fetch_daily_candle_page(run.key, stock.code)
    closed: list[TossCandle] = closed_candles(first.candles, run.now)
    value: float | None = trading_value_of(closed)
    if value is None or value < MIN_TRADING_VALUE:
        return None
    candles: list[TossCandle] = fetch_older_candles(run, stock.code, closed, first.next_before)
    store.write_data(run.root, stock.code, "candles", candles)
    return StockEntry(stock.code, stock.name, value)


def collect_candles(run: Run, stock: ListedStock) -> StockEntry | None:
    """고른 종목이면 StockEntry. 거래대금 미달이나 실패면 None (실패는 기록)."""
    if store.has_data(run.root, stock.code, "candles"):
        return entry_from_cache(run, stock)
    try:
        return fetch_candles_if_liquid(run, stock)
    except TossRefused as error:
        if error.reason in FATAL_TOSS:
            raise CollectAborted(f"토스가 조회를 받지 않았습니다 ({error.reason}).") from None
        run.fail(stock, "candles", error.reason)
        return None


def choose_stocks(run: Run, candidates: list[ListedStock]) -> list[StockEntry]:
    chosen: list[StockEntry] = []
    for number, stock in enumerate(candidates, 1):
        entry: StockEntry | None = collect_candles(run, stock)
        chosen += [entry] if entry else []
        verdict: str = "고름" if entry else "빼냄"
        run.log(f"[일봉 {number}/{len(candidates)}] {stock.code} {stock.name}: {verdict}")
    return chosen


def read_filing_day(rows: list[Row]) -> date:
    """보고서의 접수일: rcept_no 앞 8자리 (docs/dart-api.md 4절). 읽지 못하면 ValueError."""
    return datetime.strptime(str(rows[0].get("rcept_no", ""))[:8], "%Y%m%d").date()


def quarters_between(first: Quarter, last: Quarter) -> list[Quarter]:
    found: list[Quarter] = []
    quarter: Quarter = last
    while (quarter.year, quarter.number) >= (first.year, first.number):
        found.insert(0, quarter)
        quarter = quarter.previous()
    return found


def filed_report_in(book: ReportBook, quarter: Quarter) -> FiledReport | None:
    """그 연결/별도 구분의 분기 재무. 접수일은 계산에 쓴 보고서(앞 분기 포함) 가운데 늦은 날이다:
    앞 분기 보고서가 나중에 정정됐으면 그 날 전에는 이 값을 알 수 없었다."""
    rows: list[Row] | None = book.report_of(quarter)
    if not rows:
        return None
    previous: list[Row] | None = book.report_of(quarter.previous()) if quarter.number != 1 else None
    figures: QuarterFigures = quarter_figures(quarter, rows, previous)
    filed: date = max(read_filing_day(r) for r in (rows, previous) if r)
    return FiledReport(quarter.label, filed, figures.values, figures.margin, figures.missing)


def filed_report(books: tuple[ReportBook, ReportBook], quarter: Quarter) -> FiledReport | None:
    """최근 분기에서 고른 구분으로, 없으면 다른 구분으로 (도중에 연결로 바뀐 회사)."""
    for book in books:
        report: FiledReport | None = filed_report_in(book, quarter)
        if report is not None:
            return report
    return None


def filed_reports(corp_code: str, period: Period) -> list[FiledReport] | None:
    """첫 분기부터 최근 분기까지 보고서가 있는 분기의 재무, 오래된 것부터. 보고서가 없으면 None."""
    chosen: ReportBook = ReportBook(corp_code)
    latest: Quarter | None = chosen.find_latest(period.today)
    if latest is None:
        return None
    other: ReportBook = ReportBook(corp_code)
    other.fs_div = "OFS" if chosen.fs_div == "CFS" else "CFS"
    quarters: list[Quarter] = quarters_between(period.first_quarter, latest)
    return [r for q in quarters if (r := filed_report((chosen, other), q)) is not None]


def collect_financials(run: Run, stock: StockEntry, corp: Corp) -> None:
    reports: list[FiledReport] | None = filed_reports(corp.code, run.period)
    if reports is None:
        run.fail(stock, "financials", "no_report")
        return
    store.write_data(run.root, stock.code, "financials", reports)


def collect_disclosures(run: Run, stock: StockEntry, corp: Corp) -> None:
    found: list[DisclosureRecord] = read_disclosures(
        corp.code, run.period.today, since=run.period.flows_from, strict_holder=True
    )
    store.write_data(run.root, stock.code, "disclosures", found)


DART_PARTS: dict[DataKind, Callable[[Run, StockEntry, Corp], None]] = {
    "financials": collect_financials,
    "disclosures": collect_disclosures,
}


def collect_dart_part(run: Run, stock: StockEntry, kind: DataKind, corp: Corp) -> None:
    """재무나 공시 하나. 멈춰야 하는 실패(키, 요청 제한)는 DartRefused 로 올려 보낸다."""
    try:
        DART_PARTS[kind](run, stock, corp)
    except DartRefused as error:
        if error.reason in FATAL_DART:
            raise
        run.fail(stock, kind, error.reason)
    except (ValueError, KeyError, IndexError):
        run.fail(stock, kind, "dart_failed")


def collect_dart(run: Run, stock: StockEntry) -> None:
    kinds: list[DataKind] = [k for k in DART_PARTS if not store.has_data(run.root, stock.code, k)]
    if not kinds:
        return
    corp: Corp | None = corp_of(stock.code, run.period.today)
    if corp is None:
        for kind in kinds:
            run.fail(stock, kind, "not_in_dart")
        return
    for kind in kinds:
        collect_dart_part(run, stock, kind, corp)


def mark_unfetched_dart(run: Run, stocks: list[StockEntry], reason: str) -> None:
    """멈춘 뒤 받지 못한 재무·공시를 그 이유로 남긴다. 이미 다른 이유로 남은 것은 두지 않는다."""
    failed: set[tuple[str, str]] = {(f.code, f.item) for f in run.failures}
    for stock in stocks:
        for kind in DART_PARTS:
            if not store.has_data(run.root, stock.code, kind) and (stock.code, kind) not in failed:
                run.failures.append(Failure(stock.code, stock.name, kind, reason))


def collect_all_dart(run: Run, stocks: list[StockEntry]) -> None:
    """종목마다 재무와 공시. 키나 요청 제한에 걸리면 남은 종목을 그 이유로 남기고 멈춘다."""
    for number, stock in enumerate(stocks, 1):
        try:
            collect_dart(run, stock)
        except DartRefused as error:
            run.log(f"DART 받기를 멈춥니다 ({error.reason}). 다시 실행하면 이어 받습니다.")
            mark_unfetched_dart(run, stocks[number - 1 :], error.reason)
            return
        run.log(f"[DART {number}/{len(stocks)}] {stock.code} {stock.name}")


def fetch_older_flows(stock: StockEntry, flows: list[Flow], since: date) -> list[Flow]:
    """bizdate 로 since 앞까지 이어 받는다. 상장 전이라 빈 응답이면 멈춘다.

    더 옛날이 하나도 없는 줄들이 오면 (같은 쪽을 되풀이) NaverRefused("naver_changed").
    """
    while flows and flows[0].day > since:
        try:
            page: list[Flow] = fetch_flows(stock.code, flows[0].day, FLOW_PAGE_SIZE)
        except NaverRefused as error:
            if error.reason == "naver_no_data":
                return flows
            raise
        older: list[Flow] = [f for f in page if f.day < flows[0].day]
        if not older:
            raise NaverRefused("naver_changed")
        flows = older + flows
    return flows


def collect_flows(run: Run, stock: StockEntry) -> None:
    """오늘 줄은 잠정치일 수 있어 남기지 않는다 (docs/naver-api.md 5절)."""
    if store.has_data(run.root, stock.code, "flows"):
        return
    try:
        first: list[Flow] = fetch_flows(stock.code, page_size=FLOW_PAGE_SIZE)
        flows: list[Flow] = fetch_older_flows(stock, first, run.period.flows_from)
        flows = [f for f in flows if f.day < run.period.today]
    except NaverRefused as error:
        run.fail(stock, "flows", error.reason)
        return
    store.write_data(run.root, stock.code, "flows", flows)


def collect_all_flows(run: Run, stocks: list[StockEntry]) -> None:
    for number, stock in enumerate(stocks, 1):
        collect_flows(run, stock)
        run.log(f"[수급 {number}/{len(stocks)}] {stock.code} {stock.name}")


def collect_history(
    key: TossKey, now: datetime, root: Path, log: Callable[[str], None], gaps: Gaps = Gaps()
) -> Summary:
    """모으기 한 번. 고른 종목은 stocks.json, 받지 못한 것은 failures.json 에 쓴다."""
    pace_services(gaps)
    run: Run = Run(key, now, period_kept_in(root, now.date()), root, log)
    try:
        stocks: list[StockEntry] = collect_into(run)
    finally:
        store.write_failures(root, run.failures)
    return Summary(stocks=len(stocks), failures=len(run.failures))


def collect_into(run: Run) -> list[StockEntry]:
    """목록 → 일봉 → DART → 수급. 고른 종목을 돌려준다."""
    candidates: list[ListedStock] = list_candidates()
    run.log(f"대상 후보 {len(candidates)}종목. 판정 첫날 {run.period.first_day}")
    stocks: list[StockEntry] = choose_stocks(run, candidates)
    store.write_stocks(run.root, stocks)
    collect_all_dart(run, stocks)
    collect_all_flows(run, stocks)
    return stocks
