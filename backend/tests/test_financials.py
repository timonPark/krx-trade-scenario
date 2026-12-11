"""DART 분기 재무의 순수 계산 (docs/dart-api.md 4·6절)."""

from datetime import date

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
from tests.fake_dart import Figures, figure_rows, holding, report_rows

# 손익은 (단독, 누적), 매출채권은 잔액, 현금흐름은 누적.
Q3_2026: Figures = ((150, 410), (52, 130), (8, 80), 229, 87)
Q2_2026: Figures = ((140, 260), (45, 78), (37, 72), 222, 65)
Q1_2026: Figures = ((114, 114), (32, 32), (35, 35), 190, 23)
# 사업보고서는 연간 값 하나다 (단독 칸은 쓰지 않는다).
YEAR_2025: Figures = ((0, 416), (0, 117), (0, 103), 179, 65)
Q3_2025: Figures = ((103, 283), (30, 69), (33, 50), 144, 51)


def test_ended_quarters_start_from_the_last_quarter_that_ended_before_today() -> None:
    assert ended_quarters(date(2026, 12, 11), 4) == [
        Quarter(2026, 3),
        Quarter(2026, 2),
        Quarter(2026, 1),
        Quarter(2025, 4),
    ]
    assert ended_quarters(date(2026, 1, 1), 2) == [Quarter(2025, 4), Quarter(2025, 3)]
    assert ended_quarters(date(2026, 3, 31), 1) == [Quarter(2025, 4)]


def test_previous_and_year_ago_quarters() -> None:
    assert Quarter(2026, 3).previous() == Quarter(2026, 2)
    assert Quarter(2026, 1).previous() == Quarter(2025, 4)
    assert Quarter(2026, 3).year_ago() == Quarter(2025, 3)
    assert Quarter(2026, 3).label == "2026Q3"


def test_third_quarter_takes_income_from_the_report_and_cash_flow_from_two_reports() -> None:
    rows: list[Row] = figure_rows(Quarter(2026, 3), Q3_2026)
    first_half: list[Row] = figure_rows(Quarter(2026, 2), Q2_2026)

    figures: QuarterFigures = quarter_figures(Quarter(2026, 3), rows, first_half)

    assert figures.values["revenue"] == Amount(150, 410)
    assert figures.values["operating_income"] == Amount(52, 130)
    assert figures.values["net_income"] == Amount(8, 80)
    assert figures.values["receivables"] == Amount(229, 229)
    assert figures.values["operating_cash_flow"] == Amount(87 - 65, 87)
    assert figures.margin == (round(52 / 150 * 100, 2), round(130 / 410 * 100, 2))
    assert figures.missing == []


def test_first_quarter_needs_no_previous_report() -> None:
    rows: list[Row] = figure_rows(Quarter(2026, 1), Q1_2026)

    figures: QuarterFigures = quarter_figures(Quarter(2026, 1), rows, None)

    assert figures.values["operating_cash_flow"] == Amount(23, 23)
    assert figures.missing == []


def test_fourth_quarter_standalone_is_the_year_less_the_third_quarter() -> None:
    year: list[Row] = figure_rows(Quarter(2025, 4), YEAR_2025)
    nine_months: list[Row] = figure_rows(Quarter(2025, 3), Q3_2025)

    figures: QuarterFigures = quarter_figures(Quarter(2025, 4), year, nine_months)

    assert figures.values["revenue"] == Amount(416 - 283, 416)
    assert figures.values["net_income"] == Amount(103 - 50, 103)
    assert figures.values["operating_cash_flow"] == Amount(65 - 51, 65)


def test_without_the_previous_report_standalone_cash_flow_is_empty_with_a_reason() -> None:
    rows: list[Row] = figure_rows(Quarter(2026, 3), Q3_2026)

    figures: QuarterFigures = quarter_figures(Quarter(2026, 3), rows, None)

    assert figures.values["operating_cash_flow"] == Amount(None, 87)
    assert figures.missing == [("operating_cash_flow", "no_previous_report")]


def test_a_missing_account_line_is_empty_not_zero() -> None:
    no_receivables: Figures = ((114, 114), (32, 32), (35, 35), None, 23)
    rows: list[Row] = figure_rows(Quarter(2026, 1), no_receivables)

    figures: QuarterFigures = quarter_figures(Quarter(2026, 1), rows, None)

    assert figures.values["receivables"] == Amount(None, None)
    assert figures.missing == [("receivables", "not_in_report")]


def test_net_income_falls_back_to_the_comprehensive_income_statement() -> None:
    rows: list[Row] = report_rows(
        Quarter(2026, 1),
        revenue=(114, 114),
        operating_income=(32, 32),
        net_income=(35, 35),
        receivables=190,
        operating_cash_flow=23,
        net_income_statement="CIS",
    )

    assert quarter_figures(Quarter(2026, 1), rows, None).values["net_income"] == Amount(35, 35)


def test_margin_is_empty_without_revenue() -> None:
    no_revenue: Figures = ((0, 0), (-5, -5), (-3, -3), 1, -2)
    rows: list[Row] = figure_rows(Quarter(2026, 1), no_revenue)

    assert quarter_figures(Quarter(2026, 1), rows, None).margin == (None, None)


def test_largest_holder_is_the_biggest_latest_stake() -> None:
    holdings: list[Row] = [
        holding("셀트리온홀딩스", "2025-09-18", "30.66"),
        holding("국민연금공단", "2025-10-01", "8.10"),
        holding("셀트리온홀딩스", "2026-10-27", "29.80"),
    ]

    assert largest_holder(holdings) == "셀트리온홀딩스"
    assert largest_holder([]) is None


def test_largest_holder_change_is_its_bulk_holding_report_or_a_title_naming_it() -> None:
    bulk: str = "주식등의대량보유상황보고서(일반)"
    assert is_largest_holder_change(bulk, "셀트리온홀딩스", "셀트리온홀딩스")
    assert not is_largest_holder_change(bulk, "국민연금공단", "셀트리온홀딩스")
    assert is_largest_holder_change("최대주주변경", "셀트리온", None)
    assert not is_largest_holder_change("임원ㆍ주요주주특정증권등소유상황보고서", "강경두", None)


def test_an_empty_cumulative_is_reported_even_when_the_standalone_is_there() -> None:
    rows: list[Row] = figure_rows(Quarter(2026, 3), Q3_2026)
    revenue: Row = next(row for row in rows if row["account_id"] == "ifrs-full_Revenue")
    revenue["thstrm_add_amount"] = ""

    figures: QuarterFigures = quarter_figures(
        Quarter(2026, 3), rows, figure_rows(Quarter(2026, 2), Q2_2026)
    )

    assert figures.values["revenue"] == Amount(150, None)
    assert figures.margin[1] is None
    assert figures.missing == [("revenue", "not_in_report")]


def test_an_empty_value_in_this_report_is_not_blamed_on_the_previous_report() -> None:
    year: list[Row] = figure_rows(Quarter(2025, 4), YEAR_2025)
    net: Row = next(
        row for row in year if row["sj_div"] == "IS" and row["account_id"] == "ifrs-full_ProfitLoss"
    )
    net["thstrm_amount"] = "-"

    figures: QuarterFigures = quarter_figures(
        Quarter(2025, 4), year, figure_rows(Quarter(2025, 3), Q3_2025)
    )

    assert figures.values["net_income"] == Amount(None, None)
    assert figures.missing == [("net_income", "not_in_report")]


def test_revenue_and_operating_income_fall_back_to_the_comprehensive_statement() -> None:
    rows: list[Row] = figure_rows(Quarter(2026, 1), Q1_2026)
    for row in rows:
        row["sj_div"] = "CIS" if row["sj_div"] == "IS" else row["sj_div"]

    figures: QuarterFigures = quarter_figures(Quarter(2026, 1), rows, None)

    assert figures.values["revenue"] == Amount(114, 114)
    assert figures.values["operating_income"] == Amount(32, 32)


def test_a_rate_that_is_not_a_number_is_skipped_and_names_are_trimmed() -> None:
    holdings: list[Row] = [
        holding(" 셀트리온홀딩스 ", "2026-10-27", "29.80"),
        holding("누군가", "2026-11-01", "-"),
    ]

    assert largest_holder(holdings) == "셀트리온홀딩스"
    assert is_largest_holder_change(
        "주식등의대량보유상황보고서(일반)", "셀트리온홀딩스 ", "셀트리온홀딩스"
    )
