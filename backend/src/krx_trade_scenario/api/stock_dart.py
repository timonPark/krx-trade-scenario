"""종목 자료의 DART 칸: 세 분기(최근, 직전, 전년 같은 분기)의 재무와 최근 90일 공시.

docs/dart-api.md 를 따른다.

받지 못한 것은 0 이나 빈 값으로 채우지 않고 (항목, 이유) 로 돌려준다. 항목은 재무 전체가
financials, 한 분기가 financials.2026Q3, 한 값이 financials.2026Q3.revenue, 공시가 disclosures 다.
"""

from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel

from krx_trade_scenario.collect.dart import (
    DISCLOSURE_KINDS,
    DartRefused,
    corp_of,
    fetch_disclosures_of_kind,
    fetch_major_holdings,
    fetch_report,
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
)

Missing = tuple[str, str]
Period = Literal["latest", "previous", "year_ago"]
# 최근 분기를 찾을 때 거꾸로 볼 분기 수 (늦게 낸 보고서를 건너뛰고 그 앞 분기로 간다).
LATEST_SEARCH_QUARTERS: int = 4
DISCLOSURE_DAYS: int = 90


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
    operating_cash_flow: WonAmount
    operating_margin: Ratio


class Disclosure(BaseModel):
    date: date
    title: str
    kind: str
    # 최대주주 지분 변동에 해당하는 공시 (docs/dart-api.md 6절)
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


def to_financials(quarter: Quarter, period: Period, figures: QuarterFigures) -> QuarterFinancials:
    def won(name: str) -> WonAmount:
        amount: Amount = figures.values[name]
        return WonAmount(standalone=amount.standalone, cumulative=amount.cumulative)

    return QuarterFinancials(
        quarter=quarter.label,
        period=period,
        revenue=won("revenue"),
        operating_income=won("operating_income"),
        net_income=won("net_income"),
        receivables=won("receivables"),
        operating_cash_flow=won("operating_cash_flow"),
        operating_margin=Ratio(standalone=figures.margin[0], cumulative=figures.margin[1]),
    )


def read_quarter(
    book: ReportBook, quarter: Quarter, period: Period
) -> tuple[QuarterFinancials | None, list[Missing]]:
    rows: list[Row] | None = book.report_of(quarter)
    if rows is None:
        return None, [(f"financials.{quarter.label}", "no_report")]
    previous: list[Row] | None = book.report_of(quarter.previous()) if quarter.number != 1 else None
    figures: QuarterFigures = quarter_figures(quarter, rows, previous)
    missing: list[Missing] = [(f"financials.{quarter.label}.{n}", r) for n, r in figures.missing]
    return to_financials(quarter, period, figures), missing


def read_financials(corp_code: str, today: date) -> tuple[list[QuarterFinancials], list[Missing]]:
    book: ReportBook = ReportBook(corp_code)
    latest: Quarter | None = book.find_latest(today)
    if latest is None:
        return [], [("financials", "no_report")]
    periods: list[tuple[Quarter, Period]] = [
        (latest, "latest"),
        (latest.previous(), "previous"),
        (latest.year_ago(), "year_ago"),
    ]
    found: list[QuarterFinancials] = []
    missing: list[Missing] = []
    for quarter, period in periods:
        financials, quarter_missing = read_quarter(book, quarter, period)
        found += [financials] if financials else []
        missing += quarter_missing
    return found, missing


def holder_or_none(corp_code: str) -> str | None:
    """최대주주. 대량보유 보고를 받지 못하면 None 이고, 그때는 제목 규칙만 쓴다."""
    try:
        return largest_holder(fetch_major_holdings(corp_code))
    except (DartRefused, ValueError):
        return None


def to_disclosure(row: Row, kind: str, holder: str | None) -> Disclosure:
    title: str = str(row.get("report_nm") or "").strip()
    return Disclosure(
        date=datetime.strptime(str(row.get("rcept_dt")), "%Y%m%d").date(),
        title=title,
        kind=kind,
        largest_holder_change=is_largest_holder_change(title, str(row.get("flr_nm") or ""), holder),
    )


def read_disclosures(corp_code: str, today: date) -> list[Disclosure]:
    """최근 90일 공시, 최근 것부터."""
    since: date = today - timedelta(days=DISCLOSURE_DAYS)
    found: list[tuple[Row, str]] = []
    for letter, kind in DISCLOSURE_KINDS.items():
        found += [(row, kind) for row in fetch_disclosures_of_kind(corp_code, letter, since, today)]
    holder: str | None = holder_or_none(corp_code)
    found.sort(
        key=lambda pair: (str(pair[0].get("rcept_dt")), str(pair[0].get("rcept_no"))), reverse=True
    )
    return [to_disclosure(row, kind, holder) for row, kind in found]


def guarded[T](item: str, read: Callable[[], T], empty: T) -> tuple[T, list[Missing]]:
    """DART 를 부르지 못하면 빈 값과 (항목, 이유). 응답의 값이 예상 밖 모양이면 dart_failed."""
    try:
        return read(), []
    except DartRefused as error:
        return empty, [(item, error.reason)]
    except ValueError:
        return empty, [(item, "dart_failed")]


def read_dart_data(
    stock_code: str, today: date
) -> tuple[list[QuarterFinancials], list[Disclosure], list[Missing]]:
    """종목의 재무와 공시. 키가 없거나 DART 에 없는 종목이면 부르지 않거나 고유번호만 찾는다."""
    corp, missing = guarded("dart", lambda: corp_of(stock_code, today), None)
    if missing:
        reason: str = missing[0][1]
        return [], [], [("financials", reason), ("disclosures", reason)]
    if corp is None:
        return [], [], [("financials", "not_in_dart"), ("disclosures", "not_in_dart")]
    corp_code: str = corp.code
    (financials, financial_missing), financial_failure = guarded(
        "financials", lambda: read_financials(corp_code, today), ([], [])
    )
    disclosures, disclosure_missing = guarded(
        "disclosures", lambda: read_disclosures(corp_code, today), []
    )
    return financials, disclosures, financial_missing + financial_failure + disclosure_missing


def read_stock_name(stock_code: str, today: date) -> tuple[str | None, list[Missing]]:
    """DART 회사 목록의 회사 이름. 받지 못하면 None 과 (name, 이유)."""
    corp, missing = guarded("name", lambda: corp_of(stock_code, today), None)
    if missing:
        return None, missing
    if corp is None:
        return None, [("name", "not_in_dart")]
    return corp.name, []
