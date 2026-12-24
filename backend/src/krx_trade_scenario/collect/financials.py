"""DART 분기 재무의 계산. 순수 함수다: 받은 보고서의 줄과 날짜만 쓴다 (docs/dart-api.md 4·6절).

손익(IS)은 보고서가 분기 단독과 누적을 함께 준다. 사업보고서는 연간 값 하나뿐이라 4분기 단독은
연간에서 3분기 누적을 뺀다. 현금흐름(CF)은 누적만 오므로 단독은 같은 해 앞 분기 누적을 뺀다.
매출채권(BS)은 분기말 잔액이라 단독과 누적이 같다. 없는 값은 0 이 아니라 None 이다.
매출채권은 회사마다, 같은 회사도 해마다 다른 계정으로 내므로 있는 계정을 모두 담아 두고, 견줄 두
분기를 아는 쪽이 같은 계정을 고른다 (use_shared_receivables).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date

Row = dict[str, object]
# 분기 → DART 보고서 코드 (1분기, 반기, 3분기, 사업보고서).
REPORT_CODES: dict[int, str] = {1: "11013", 2: "11012", 3: "11014", 4: "11011"}
QUARTER_END_MONTH_DAY: dict[int, tuple[int, int]] = {
    1: (3, 31),
    2: (6, 30),
    3: (9, 30),
    4: (12, 31),
}
# 값 이름 → (찾는 표 차례, 계정 ID). 계정 이름은 보고서마다 바뀌어 ID 로 고른다.
# 손익은 손익계산서(IS)에 없으면 포괄손익계산서(CIS)에서 찾는다 (단일 포괄손익계산서 회사).
ACCOUNTS: dict[str, tuple[tuple[str, ...], str]] = {
    "revenue": (("IS", "CIS"), "ifrs-full_Revenue"),
    "operating_income": (("IS", "CIS"), "dart_OperatingIncomeLoss"),
    "net_income": (("IS", "CIS"), "ifrs-full_ProfitLoss"),
    "operating_cash_flow": (("CF",), "ifrs-full_CashFlowsFromUsedInOperatingActivities"),
}
# 매출채권 계정을 찾는 차례 (docs/dart-api.md 4절).
FIRST_RECEIVABLES_ACCOUNT: str = "ifrs-full_CurrentTradeReceivables"
# 매출채권및기타채권: 미수금 등이 섞인 금액이다.
RECEIVABLES_WITH_OTHERS: str = "ifrs-full_TradeAndOtherCurrentReceivables"
RECEIVABLES_ACCOUNTS: tuple[str, ...] = (
    FIRST_RECEIVABLES_ACCOUNT,
    "dart_ShortTermTradeReceivable",
    "ifrs-full_TradeReceivables",
    RECEIVABLES_WITH_OTHERS,
)
RECEIVABLES: str = "receivables"
# 분기마다 구하는 다섯 값. 빠진 값의 이유도 이 차례로 담는다.
VALUE_NAMES: tuple[str, ...] = (
    "revenue",
    "operating_income",
    "net_income",
    RECEIVABLES,
    "operating_cash_flow",
)
BULK_HOLDING_TITLE: str = "주식등의대량보유상황보고서"


@dataclass(frozen=True)
class Quarter:
    year: int
    number: int

    @property
    def label(self) -> str:
        return f"{self.year}Q{self.number}"

    @property
    def end(self) -> date:
        month, day = QUARTER_END_MONTH_DAY[self.number]
        return date(self.year, month, day)

    def previous(self) -> "Quarter":
        return (
            Quarter(self.year - 1, 4) if self.number == 1 else Quarter(self.year, self.number - 1)
        )

    def year_ago(self) -> "Quarter":
        return Quarter(self.year - 1, self.number)


@dataclass(frozen=True)
class Amount:
    """원 단위. standalone 은 그 분기 3개월, cumulative 는 그해 1월부터 그 분기말까지."""

    standalone: int | None
    cumulative: int | None


@dataclass(frozen=True)
class QuarterFigures:
    values: dict[str, Amount]
    # 영업이익률(%) (단독, 누적). 매출액이 없거나 0 이면 None.
    margin: tuple[float | None, float | None]
    # (값 이름, 이유): not_in_report 계정 줄이나 이번 보고서의 값이 없음,
    # no_previous_report 단독을 구할 앞 분기 보고서가 없음.
    missing: list[tuple[str, str]]
    # 보고서에 금액이 있는 매출채권 계정 → 분기말 잔액, 찾는 차례대로.
    # values 의 매출채권은 이 가운데 맨 앞의 것이다.
    receivables_by_account: dict[str, int] = field(default_factory=dict)

    @property
    def receivables_account(self) -> str | None:
        """values 의 매출채권이 온 계정. 매출채권이 없으면 None."""
        return next(iter(self.receivables_by_account), None)


def ended_quarters(today: date, count: int) -> list[Quarter]:
    """오늘 전에 끝난 분기 count 개, 최근 것부터."""
    quarter: Quarter = Quarter(today.year, 4)
    while quarter.end >= today:
        quarter = quarter.previous()
    found: list[Quarter] = []
    for _ in range(count):
        found.append(quarter)
        quarter = quarter.previous()
    return found


def parse_amount(value: object) -> int | None:
    """ "1,234" 이나 "-5" 같은 문자열을 정수로. 비었거나 "-" 면 None."""
    text: str = str(value or "").replace(",", "").strip()
    if text in ("", "-"):
        return None
    return int(text)


def find_account(rows: Sequence[Row], statements: tuple[str, ...], account_id: str) -> Row | None:
    for statement in statements:
        for row in rows:
            if row.get("sj_div") == statement and row.get("account_id") == account_id:
                return row
    return None


def find_line(rows: Sequence[Row], name: str) -> Row | None:
    statements, account_id = ACCOUNTS[name]
    return find_account(rows, statements, account_id)


def receivables_in(rows: Sequence[Row]) -> dict[str, int]:
    """재무상태표에 금액이 있는 매출채권 계정 → 분기말 잔액, 찾는 차례대로."""
    found: dict[str, int] = {}
    for account_id in RECEIVABLES_ACCOUNTS:
        row: Row | None = find_account(rows, ("BS",), account_id)
        balance: int | None = parse_amount(row.get("thstrm_amount")) if row else None
        if balance is not None:
            found[account_id] = balance
    return found


def statement_of(name: str) -> str:
    """값의 성격: IS 손익(단독·누적이 옴), CF 현금흐름(누적만)."""
    return ACCOUNTS[name][0][0]


def cumulative_of(name: str, row: Row, quarter: Quarter) -> int | None:
    """연초부터의 누적.

    손익 2·3분기는 thstrm_add, 그 밖(1분기, 사업보고서, 현금흐름)은 thstrm.
    """
    if statement_of(name) == "IS" and quarter.number in (2, 3):
        return parse_amount(row.get("thstrm_add_amount"))
    return parse_amount(row.get("thstrm_amount"))


def needs_previous_report(name: str, quarter: Quarter) -> bool:
    """단독을 구하려면 같은 해 앞 분기 누적을 빼야 하는가: 2~4분기 현금흐름, 4분기 손익."""
    if quarter.number == 1:
        return False
    return statement_of(name) == "CF" or quarter.number == 4


def standalone_in_report(name: str, row: Row, quarter: Quarter) -> int | None:
    """보고서만으로 아는 단독: 1~3분기 손익, 1분기 현금흐름."""
    if quarter.number == 1:
        return cumulative_of(name, row, quarter)
    return parse_amount(row.get("thstrm_amount"))


def previous_cumulative(
    name: str, previous_rows: Sequence[Row] | None, quarter: Quarter
) -> int | None:
    """같은 해 앞 분기 보고서의 누적. 보고서나 그 줄, 그 값이 없으면 None."""
    previous_line: Row | None = find_line(previous_rows, name) if previous_rows else None
    return None if previous_line is None else cumulative_of(name, previous_line, quarter.previous())


def standalone_of(
    name: str, row: Row, previous_rows: Sequence[Row] | None, quarter: Quarter
) -> tuple[int | None, str | None]:
    """단독과, 비었으면 그 이유.

    이번 보고서의 값이 비면 not_in_report, 앞 분기 보고서가 없으면 no_previous_report.
    """
    if not needs_previous_report(name, quarter):
        value: int | None = standalone_in_report(name, row, quarter)
        return value, None if value is not None else "not_in_report"
    cumulative: int | None = cumulative_of(name, row, quarter)
    if cumulative is None:
        return None, "not_in_report"
    before: int | None = previous_cumulative(name, previous_rows, quarter)
    return (None, "no_previous_report") if before is None else (cumulative - before, None)


def amount_of(
    name: str, rows: Sequence[Row], previous_rows: Sequence[Row] | None, quarter: Quarter
) -> tuple[Amount, str | None]:
    """값 하나와, 단독이나 누적 어느 쪽이든 비었으면 그 이유."""
    row: Row | None = find_line(rows, name)
    if row is None:
        return Amount(None, None), "not_in_report"
    cumulative: int | None = cumulative_of(name, row, quarter)
    standalone, reason = standalone_of(name, row, previous_rows, quarter)
    if reason is None and cumulative is None:
        reason = "not_in_report"
    return Amount(standalone, cumulative), reason


def balance_of(receivables: dict[str, int]) -> tuple[Amount, str | None]:
    """차례가 가장 앞선 계정의 매출채권과, 어느 계정에도 없으면 그 이유."""
    balance: int | None = next(iter(receivables.values()), None)
    return Amount(balance, balance), None if balance is not None else "not_in_report"


def margin_percent(operating_income: int | None, revenue: int | None) -> float | None:
    if operating_income is None or not revenue:
        return None
    return round(operating_income / revenue * 100, 2)


def margins_of(values: dict[str, Amount]) -> tuple[float | None, float | None]:
    """영업이익률(%) (단독, 누적)."""
    income: Amount = values["operating_income"]
    revenue: Amount = values["revenue"]
    return (
        margin_percent(income.standalone, revenue.standalone),
        margin_percent(income.cumulative, revenue.cumulative),
    )


def quarter_figures(
    quarter: Quarter, rows: Sequence[Row], previous_rows: Sequence[Row] | None
) -> QuarterFigures:
    """다섯 값과 영업이익률.

    그 분기 보고서의 줄과, 같은 해 앞 분기 보고서의 줄(1분기면 필요 없음)로 구한다.
    """
    values: dict[str, Amount] = {}
    missing: list[tuple[str, str]] = []
    receivables: dict[str, int] = receivables_in(rows)
    for name in VALUE_NAMES:
        values[name], reason = (
            balance_of(receivables)
            if name == RECEIVABLES
            else amount_of(name, rows, previous_rows, quarter)
        )
        if reason is not None:
            missing.append((name, reason))
    return QuarterFigures(values, margins_of(values), missing, receivables)


def shared_receivables_account(latest: QuarterFigures, year_ago: QuarterFigures) -> str | None:
    """두 분기에 함께 있는 매출채권 계정 가운데 차례가 앞선 것. 없으면 None."""
    return next(
        (a for a in latest.receivables_by_account if a in year_ago.receivables_by_account), None
    )


def with_receivables_account(figures: QuarterFigures, account_id: str) -> QuarterFigures:
    """매출채권을 그 계정의 금액으로 바꾼 재무. 그 계정이 없는 분기면 그대로다."""
    balance: int | None = figures.receivables_by_account.get(account_id)
    if balance is None:
        return figures
    return replace(
        figures,
        values={**figures.values, RECEIVABLES: Amount(balance, balance)},
        receivables_by_account={account_id: balance},
    )


def use_shared_receivables(
    figures: dict[Quarter, QuarterFigures], latest: Quarter
) -> dict[Quarter, QuarterFigures]:
    """최근 분기와 전년 같은 분기에 함께 있는 계정으로 분기마다 매출채권을 맞춘다.

    뜻이 다른 두 금액을 견주지 않기 위해서다. 함께 있는 계정이 없으면 분기마다 차례가 앞선 계정
    그대로 둔다.
    """
    year_ago: Quarter = latest.year_ago()
    if latest not in figures or year_ago not in figures:
        return figures
    shared: str | None = shared_receivables_account(figures[latest], figures[year_ago])
    if shared is None:
        return figures
    return {quarter: with_receivables_account(f, shared) for quarter, f in figures.items()}


def stake_rate(item: Row) -> float | None:
    """보유 비율(%). "-" 처럼 숫자가 아니면 None."""
    try:
        return float(str(item.get("stkrt") or "").replace(",", ""))
    except ValueError:
        return None


def largest_holder(holdings: Sequence[Row]) -> str | None:
    """대량보유 보고(오래된 것부터)에서 보고자마다 마지막 비율을 보고, 가장 큰 보고자."""
    latest: dict[str, float] = {}
    for item in holdings:
        rate: float | None = stake_rate(item)
        if rate is not None:
            latest[str(item.get("repror") or "").strip()] = rate
    if not latest:
        return None
    return max(latest, key=lambda name: latest[name])


def is_largest_holder_change(title: str, filer: str, holder: str | None) -> bool:
    """제목에 "최대주주"가 있거나, 최대주주가 낸 대량보유 상황보고서면 최대주주 지분 변동이다."""
    if "최대주주" in title:
        return True
    return holder is not None and filer.strip() == holder and title.startswith(BULK_HOLDING_TITLE)
