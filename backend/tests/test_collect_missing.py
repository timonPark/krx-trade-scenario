from krx_trade_scenario.collect.missing import (
    DAILY,
    FLOWS,
    PRICE,
    Missing,
    exact_reason,
    financial_item,
    reason_for,
)

DAILY_FAILED: Missing = Missing(DAILY, "unreachable")
PRICE_FAILED: Missing = Missing(PRICE, "rate_limited")


def test_financial_item_names_a_quarter_and_a_value() -> None:
    assert financial_item("2026Q3") == "financials.2026Q3"
    assert financial_item("2026Q3", "revenue") == "financials.2026Q3.revenue"


def test_reason_for_finds_the_item_itself() -> None:
    assert reason_for([DAILY_FAILED], DAILY) == DAILY_FAILED


def test_reason_for_finds_an_item_below() -> None:
    below: Missing = Missing(financial_item("2026Q3", "revenue"), "not_in_report")
    assert reason_for([below], "financials") == below


def test_reason_for_skips_an_item_that_only_starts_the_same() -> None:
    assert reason_for([Missing("flowsX", "unreachable")], FLOWS) is None


def test_reason_for_returns_the_first_in_the_list_among_items() -> None:
    assert reason_for([DAILY_FAILED, PRICE_FAILED], PRICE, DAILY) == DAILY_FAILED


def test_reason_for_is_none_when_nothing_matches() -> None:
    assert reason_for([PRICE_FAILED], DAILY) is None


def test_exact_reason_does_not_look_below() -> None:
    below: Missing = Missing(financial_item("2026Q3", "revenue"), "not_in_report")
    assert exact_reason([below], financial_item("2026Q3")) is None
    assert exact_reason([below], financial_item("2026Q3", "revenue")) == below
