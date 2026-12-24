"""종목 자료의 DART 칸: 회사 이름, 세 분기(최근, 직전, 전년 같은 분기)의 재무, 최근 90일 공시.

docs/dart-api.md 를 따른다.

받지 못한 것은 0 이나 빈 값으로 채우지 않고 Missing 으로 돌려준다. 항목은 재무 전체가
financials, 한 분기가 financials.2026Q3, 한 값이 financials.2026Q3.revenue, 공시가 disclosures,
회사 이름이 name 이다.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal

from krx_trade_scenario.collect.dart import (
    DISCLOSURE_KINDS,
    corp_of,
    fetch_disclosures_of_kind,
    fetch_major_holdings,
    fetch_report,
    filing_corp_of,
)
from krx_trade_scenario.collect.financials import (
    Amount,
    Quarter,
    QuarterFigures,
    Row,
    ended_quarters,
    is_largest_holder_change,
    largest_holder,
    quarter_figures,
    use_shared_receivables,
)
from krx_trade_scenario.collect.missing import (
    DART,
    DISCLOSURES,
    FINANCIALS,
    NAME,
    Missing,
    financial_item,
)
from krx_trade_scenario.outbound import ServiceRefused

Period = Literal["latest", "previous", "year_ago"]
# 최근 분기를 찾을 때 거꾸로 볼 분기 수 (늦게 낸 보고서를 건너뛰고 그 앞 분기로 간다).
LATEST_SEARCH_QUARTERS: int = 4
DISCLOSURE_DAYS: int = 90


@dataclass(frozen=True)
class QuarterReport:
    """한 분기의 재무. values 는 값 이름(revenue 등) → 원 단위 단독·누적, margin 은 영업이익률(%)
    (단독, 누적). 없는 값은 None 이고 이유는 Missing 에 있다. receivables_account 는 매출채권이 온
    계정 ID 이고, 매출채권이 없으면 None 이다."""

    quarter: str
    period: Period
    values: dict[str, Amount]
    margin: tuple[float | None, float | None]
    receivables_account: str | None = None


@dataclass(frozen=True)
class DisclosureRecord:
    """공시 한 건. largest_holder_change 는 최대주주 지분 변동 공시 (docs/dart-api.md 6절)."""

    date: date
    title: str
    kind: str
    largest_holder_change: bool


class ReportBook:
    """한 요청에서 받은 보고서. 같은 분기를 두 번 부르지 않는다.

    연결/별도는 최근 분기에서 정해 세 분기에 같이 쓴다.
    """

    def __init__(self, corp_code: str) -> None:
        self.corp_code: str = corp_code
        self.fs_div: str = "CFS"
        self.reports: dict[Quarter, list[Row] | None] = {}

    def report_of(self, quarter: Quarter) -> list[Row] | None:
        if quarter not in self.reports:
            self.reports[quarter] = fetch_report(self.corp_code, quarter, self.fs_div)
        return self.reports[quarter]

    def find_latest(self, today: date) -> Quarter | None:
        """오늘 전에 끝난 분기부터 거꾸로, 연결(CFS) 또는 별도(OFS) 보고서가 처음 있는 분기."""
        for quarter in ended_quarters(today, LATEST_SEARCH_QUARTERS):
            for fs_div in ("CFS", "OFS"):
                rows: list[Row] | None = fetch_report(self.corp_code, quarter, fs_div)
                if rows:
                    self.fs_div = fs_div
                    self.reports[quarter] = rows
                    return quarter
        return None


def to_report(quarter: Quarter, period: Period, figures: QuarterFigures) -> QuarterReport:
    return QuarterReport(
        quarter.label, period, figures.values, figures.margin, figures.receivables_account
    )


def report_periods(latest: Quarter) -> list[tuple[Quarter, Period]]:
    return [(latest, "latest"), (latest.previous(), "previous"), (latest.year_ago(), "year_ago")]


def quarter_reports(
    figures: dict[Quarter, QuarterFigures], latest: Quarter
) -> tuple[list[QuarterReport], list[Missing]]:
    """최근·직전·전년 같은 분기의 재무. figures 에 없는 분기는 financials.<분기> no_report,
    빠진 값은 financials.<분기>.<값> 과 그 이유다."""
    found: list[QuarterReport] = []
    missing: list[Missing] = []
    comparable: dict[Quarter, QuarterFigures] = use_shared_receivables(figures, latest)
    for quarter, period in report_periods(latest):
        one_quarter: QuarterFigures | None = comparable.get(quarter)
        if one_quarter is None:
            missing.append(Missing(financial_item(quarter.label), "no_report"))
            continue
        found.append(to_report(quarter, period, one_quarter))
        missing += [Missing(financial_item(quarter.label, n), r) for n, r in one_quarter.missing]
    return found, missing


def read_figures(book: ReportBook, quarter: Quarter) -> QuarterFigures | None:
    """그 분기의 재무. 보고서가 없으면 None."""
    rows: list[Row] | None = book.report_of(quarter)
    if rows is None:
        return None
    previous: list[Row] | None = book.report_of(quarter.previous()) if quarter.number != 1 else None
    return quarter_figures(quarter, rows, previous)


def read_period_figures(book: ReportBook, latest: Quarter) -> dict[Quarter, QuarterFigures]:
    """최근·직전·전년 같은 분기 가운데 보고서가 있는 분기의 재무."""
    figures: dict[Quarter, QuarterFigures] = {}
    for quarter, _ in report_periods(latest):
        one_quarter: QuarterFigures | None = read_figures(book, quarter)
        if one_quarter is not None:
            figures[quarter] = one_quarter
    return figures


def read_financials(corp_code: str, today: date) -> tuple[list[QuarterReport], list[Missing]]:
    book: ReportBook = ReportBook(corp_code)
    latest: Quarter | None = book.find_latest(today)
    if latest is None:
        return [], [Missing(FINANCIALS, "no_report")]
    return quarter_reports(read_period_figures(book, latest), latest)


def holder_or_none(corp_code: str) -> str | None:
    """최대주주. 대량보유 보고를 받지 못하면 None 이고, 그때는 제목 규칙만 쓴다."""
    try:
        return largest_holder(fetch_major_holdings(corp_code))
    except (ServiceRefused, ValueError):
        return None


def to_disclosure(row: Row, kind: str, holder: str | None) -> DisclosureRecord:
    title: str = str(row.get("report_nm") or "").strip()
    return DisclosureRecord(
        date=datetime.strptime(str(row.get("rcept_dt")), "%Y%m%d").date(),
        title=title,
        kind=kind,
        largest_holder_change=is_largest_holder_change(title, str(row.get("flr_nm") or ""), holder),
    )


def read_disclosures(
    corp_code: str, today: date, since: date | None = None, strict_holder: bool = False
) -> list[DisclosureRecord]:
    """since(없으면 90일 전)부터 오늘까지의 공시, 최근 것부터.

    strict_holder 면 대량보유 보고를 받지 못했을 때 제목 규칙으로 넘어가지 않고 ServiceRefused 를
    올려 보낸다 (과거 자료 모으기는 덜 된 공시를 완성본으로 남기지 않는다).
    """
    since = since or today - timedelta(days=DISCLOSURE_DAYS)
    found: list[tuple[Row, str]] = []
    for letter, kind in DISCLOSURE_KINDS.items():
        found += [(row, kind) for row in fetch_disclosures_of_kind(corp_code, letter, since, today)]
    holder: str | None = (
        largest_holder(fetch_major_holdings(corp_code))
        if strict_holder
        else holder_or_none(corp_code)
    )
    found.sort(
        key=lambda pair: (str(pair[0].get("rcept_dt")), str(pair[0].get("rcept_no"))), reverse=True
    )
    return [to_disclosure(row, kind, holder) for row, kind in found]


def guarded[T](item: str, read: Callable[[], T], empty: T) -> tuple[T, list[Missing]]:
    """DART 를 부르지 못하면 빈 값과 Missing. 응답의 값이 예상 밖 모양이면 dart_failed."""
    try:
        return read(), []
    except ServiceRefused as error:
        return empty, [Missing(item, error.reason)]
    except ValueError:
        return empty, [Missing(item, "dart_failed")]


def read_dart(
    stock_code: str, today: date
) -> tuple[list[QuarterReport], list[DisclosureRecord], list[Missing]]:
    """종목의 재무와 공시. 키가 없거나 DART 에 없는 종목이면 부르지 않거나 고유번호만 찾는다."""
    corp, missing = guarded(DART, lambda: filing_corp_of(stock_code, today), None)
    if missing:
        reason: str = missing[0].reason
        return [], [], [Missing(FINANCIALS, reason), Missing(DISCLOSURES, reason)]
    if corp is None:
        return [], [], [Missing(FINANCIALS, "not_in_dart"), Missing(DISCLOSURES, "not_in_dart")]
    corp_code: str = corp.code
    (financials, financial_missing), financial_failure = guarded(
        FINANCIALS, lambda: read_financials(corp_code, today), ([], [])
    )
    disclosures, disclosure_missing = guarded(
        DISCLOSURES, lambda: read_disclosures(corp_code, today), []
    )
    return financials, disclosures, financial_missing + financial_failure + disclosure_missing


def read_name(stock_code: str, today: date) -> tuple[str | None, list[Missing]]:
    """DART 회사 목록의 회사 이름. 받지 못하면 None 과 Missing("name", 이유)."""
    corp, missing = guarded(NAME, lambda: corp_of(stock_code, today), None)
    if missing:
        return None, missing
    if corp is None:
        return None, [Missing(NAME, "not_in_dart")]
    return corp.name, []
