"""최근·직전·전년 같은 분기를 고르고 빠진 것에 이름을 붙이는 순수 함수."""

from krx_trade_scenario.collect.financials import Amount, Quarter, QuarterFigures
from krx_trade_scenario.collect.missing import Missing
from krx_trade_scenario.collect.stock_dart import QuarterReport, quarter_reports

LATEST: Quarter = Quarter(2026, 3)
FULL: QuarterFigures = QuarterFigures({"revenue": Amount(10, 30)}, (12.5, 11.0), [])


def figures_for(*quarters: Quarter) -> dict[Quarter, QuarterFigures]:
    return {quarter: FULL for quarter in quarters}


def test_three_quarters_come_with_their_periods() -> None:
    figures: dict[Quarter, QuarterFigures] = figures_for(LATEST, Quarter(2026, 2), Quarter(2025, 3))
    reports, missing = quarter_reports(figures, LATEST)
    assert [(r.quarter, r.period) for r in reports] == [
        ("2026Q3", "latest"),
        ("2026Q2", "previous"),
        ("2025Q3", "year_ago"),
    ]
    assert reports[0] == QuarterReport("2026Q3", "latest", FULL.values, FULL.margin)
    assert missing == []


def test_a_missing_previous_quarter_is_named() -> None:
    reports, missing = quarter_reports(figures_for(LATEST, Quarter(2025, 3)), LATEST)
    assert [r.quarter for r in reports] == ["2026Q3", "2025Q3"]
    assert missing == [Missing("financials.2026Q2", "no_report")]


def test_a_missing_year_ago_quarter_is_named() -> None:
    reports, missing = quarter_reports(figures_for(LATEST, Quarter(2026, 2)), LATEST)
    assert [r.quarter for r in reports] == ["2026Q3", "2026Q2"]
    assert missing == [Missing("financials.2025Q3", "no_report")]


def test_missing_values_are_named_under_their_quarter() -> None:
    partial: QuarterFigures = QuarterFigures(
        {"revenue": Amount(None, None)}, (None, None), [("revenue", "not_in_report")]
    )
    figures: dict[Quarter, QuarterFigures] = figures_for(Quarter(2026, 2), Quarter(2025, 3))
    reports, missing = quarter_reports({**figures, LATEST: partial}, LATEST)
    assert len(reports) == 3
    assert missing == [Missing("financials.2026Q3.revenue", "not_in_report")]


def test_missing_items_come_latest_then_previous_then_year_ago() -> None:
    two_gone: QuarterFigures = QuarterFigures(
        {}, (None, None), [("revenue", "not_in_report"), ("receivables", "not_in_report")]
    )
    one_gone: QuarterFigures = QuarterFigures({}, (None, None), [("revenue", "not_in_report")])
    _, missing = quarter_reports({LATEST: two_gone, Quarter(2025, 3): one_gone}, LATEST)
    assert missing == [
        Missing("financials.2026Q3.revenue", "not_in_report"),
        Missing("financials.2026Q3.receivables", "not_in_report"),
        Missing("financials.2026Q2", "no_report"),
        Missing("financials.2025Q3.revenue", "not_in_report"),
    ]


def test_other_quarters_are_left_out() -> None:
    figures: dict[Quarter, QuarterFigures] = figures_for(
        Quarter(2025, 2), LATEST, Quarter(2026, 1), Quarter(2026, 2), Quarter(2025, 3)
    )
    reports, missing = quarter_reports(figures, LATEST)
    assert [r.quarter for r in reports] == ["2026Q3", "2026Q2", "2025Q3"]
    assert missing == []
