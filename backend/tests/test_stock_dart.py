"""종목 자료의 재무와 공시 (가짜 DART 서버, docs/dart-api.md)."""

import logging
from collections.abc import Callable
from datetime import date

import pytest
import time_machine
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.collect.financials import Quarter
from krx_trade_scenario.collect.stock_dart import read_dart
from tests.fake_dart import EOK as FAKE_EOK
from tests.fake_dart import (
    FAKE_DART_KEY,
    FakeDart,
    Figures,
    celltrion_reports,
    figure_rows,
    replace_receivables,
)
from tests.fake_server import closed_port_url
from tests.fake_toss import FakeToss

EOK: int = 100_000_000
TODAY: str = "2026-12-11 10:00 +0900"
Data = dict[str, object]
DART_ITEMS: tuple[str, ...] = ("financials", "disclosures")


def read_stock(client: TestClient, stock_code: str = "068270") -> Response:
    with time_machine.travel(TODAY):
        return client.get(f"/api/stocks/{stock_code}/dart")


def won(standalone: int | None, cumulative: int | None) -> dict[str, int | None]:
    def times(value: int | None) -> int | None:
        return None if value is None else value * EOK

    return {"standalone": times(standalone), "cumulative": times(cumulative)}


def test_three_quarters_of_five_values_with_margins(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    data: Data = read_stock(toss_connected()).json()

    financials: list[Data] = data["financials"]  # type: ignore[assignment]
    periods: list[str] = ["2026Q3 latest", "2026Q2 previous", "2025Q3 year_ago"]
    assert [f"{f['quarter']} {f['period']}" for f in financials] == periods
    latest: Data = financials[0]
    assert [latest[name] for name in ("revenue", "operating_income", "net_income")] == [
        won(15755, 41142), won(5252, 12989), won(783, 7995)
    ]  # fmt: skip
    assert latest["receivables"] == won(22908, 22908)
    assert latest["operating_cash_flow"] == won(8684 - 6514, 8684)
    assert latest["operating_margin"] == {
        "standalone": round(5252 / 15755 * 100, 2),
        "cumulative": round(12989 / 41142 * 100, 2),
    }
    assert financials[2]["operating_cash_flow"] == won(5061 - 3015, 5061)
    assert data["missing"] == []


def test_recent_disclosures_come_newest_first_with_their_kind(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    data: Data = read_stock(toss_connected()).json()

    assert data["disclosures"][0] == {  # type: ignore[index]
        "date": "2026-11-16",
        "title": "분기보고서 (2026.09)",
        "kind": "정기공시",
        "largest_holder_change": False,
    }


def test_the_largest_holders_bulk_holding_report_is_marked(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    disclosures: list[Data] = read_stock(toss_connected()).json()["disclosures"]

    marked: list[tuple[object, object]] = [
        (d["title"], d["kind"]) for d in disclosures if d["largest_holder_change"]
    ]
    assert marked == [("주식등의대량보유상황보고서(일반)", "지분공시")]
    assert len(disclosures) == 4
    assert all(not str(d["title"]).endswith(" ") for d in disclosures)


def test_a_stock_without_financials_is_listed_with_the_reason(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.reports = {}

    data: Data = read_stock(toss_connected()).json()

    assert data["financials"] == []
    assert data["missing"] == [{"item": "financials", "reason": "no_report"}]


def test_a_missing_quarter_is_left_out_with_its_reason(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    del fake_dart.reports[(Quarter(2025, 3), "CFS")]

    data: Data = read_stock(toss_connected()).json()

    assert [f["quarter"] for f in data["financials"]] == ["2026Q3", "2026Q2"]  # type: ignore[attr-defined]
    assert data["missing"] == [{"item": "financials.2025Q3", "reason": "no_report"}]


def test_a_stock_not_in_dart_says_so(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    data: Data = read_stock(toss_connected(), "005930").json()

    assert data["missing"] == [
        {"item": "financials", "reason": "not_in_dart"},
        {"item": "disclosures", "reason": "not_in_dart"},
    ]


def test_without_a_dart_key_nothing_is_asked_of_dart(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_dart: FakeDart,
    use_settings: Callable[..., None],
) -> None:
    use_settings(KRX_DART_KEY="  ")

    data: Data = read_stock(toss_connected()).json()

    assert data["missing"] == [
        {"item": "financials", "reason": "no_dart_key"},
        {"item": "disclosures", "reason": "no_dart_key"},
    ]
    assert fake_dart.requests == []


def test_a_refused_key_and_a_limit_are_told_apart(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_dart: FakeDart,
    use_settings: Callable[..., None],
) -> None:
    client: TestClient = toss_connected()
    use_settings(KRX_DART_KEY="not-the-registered-key")
    assert read_stock(client).json()["missing"] == [
        {"item": "financials", "reason": "dart_key_refused"},
        {"item": "disclosures", "reason": "dart_key_refused"},
    ]

    use_settings(KRX_DART_KEY=FAKE_DART_KEY)
    fake_dart.forced_status = "020"
    data: Data = read_stock(client).json()
    assert data["missing"] == [
        {"item": "financials", "reason": "dart_limit"},
        {"item": "disclosures", "reason": "dart_limit"},
    ]


def test_unreachable_dart_empties_only_dart_items(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    use_settings: Callable[..., None],
) -> None:
    use_settings(KRX_DART_KEY=FAKE_DART_KEY)

    data: Data = read_stock(toss_connected()).json()

    assert data["missing"] == [
        {"item": "financials", "reason": "dart_unreachable"},
        {"item": "disclosures", "reason": "dart_unreachable"},
    ]


def test_separate_statements_are_used_when_there_are_no_consolidated_ones(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.reports = {(q, "OFS"): rows for (q, _), rows in celltrion_reports().items()}

    data: Data = read_stock(toss_connected()).json()

    assert len(data["financials"]) == 3  # type: ignore[arg-type]
    fs_divs: set[str] = {
        p["fs_div"] for path, p in fake_dart.requests if path.endswith("AcntAll.json")
    }
    assert fs_divs == {"CFS", "OFS"}
    assert [p["fs_div"] for path, p in fake_dart.requests if path.endswith("AcntAll.json")][
        -1
    ] == "OFS"


def test_corp_codes_are_downloaded_once_a_day(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    client: TestClient = toss_connected()
    read_stock(client)
    read_stock(client)

    assert fake_dart.paths().count("/api/corpCode.xml") == 1


def test_the_dart_key_is_in_no_response_or_log(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_dart: FakeDart,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    client: TestClient = toss_connected()

    ok: Response = read_stock(client)
    fake_dart.forced_status = "020"
    refused: Response = read_stock(client)

    assert fake_dart.requests[0][1]["crtfc_key"] == FAKE_DART_KEY
    for text in (ok.text, refused.text, caplog.text):
        assert FAKE_DART_KEY not in text


@pytest.mark.parametrize(
    ("base_url", "reason"), [("fake", "dart_key_refused"), ("closed", "dart_unreachable")]
)
def test_a_refused_or_unreachable_key_is_in_no_response_or_log(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_dart: FakeDart,
    use_settings: Callable[..., None],
    caplog: pytest.LogCaptureFixture,
    base_url: str,
    reason: str,
) -> None:
    caplog.set_level(logging.DEBUG)
    client: TestClient = toss_connected()
    other_key: str = "other-dart-key-0123456789abcdefghijklmn"
    use_settings(KRX_DART_KEY=other_key)
    if base_url == "closed":
        use_settings(KRX_DART_BASE_URL=closed_port_url())

    response: Response = read_stock(client)

    expected: list[dict[str, str]] = [{"item": n, "reason": reason} for n in DART_ITEMS]
    assert response.json()["missing"] == expected
    assert other_key not in response.text
    assert other_key not in caplog.text


# 2027-04-10: 2026 사업보고서가 나온 뒤. 최근 분기가 4분기라 직전은 3분기, 전년은 2025 4분기.
YEAR_2026: Figures = ((0, 55000), (0, 17000), (0, 12000), 25000, 11000)
YEAR_2025: Figures = ((0, 41625), (0, 11685), (0, 10315), 17904, 6461)


def test_a_fourth_quarter_latest_takes_the_year_less_nine_months(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    reports: dict[Quarter, Figures] = {Quarter(2026, 4): YEAR_2026, Quarter(2025, 4): YEAR_2025}
    for quarter, figures in reports.items():
        fake_dart.reports[(quarter, "CFS")] = figure_rows(quarter, figures, FAKE_EOK)

    with time_machine.travel("2027-04-10 10:00 +0900"):
        data: Data = toss_connected().get("/api/stocks/068270/dart").json()

    financials: list[Data] = data["financials"]  # type: ignore[assignment]
    assert [f["quarter"] for f in financials] == ["2026Q4", "2026Q3", "2025Q4"]
    assert financials[0]["revenue"] == won(55000 - 41142, 55000)
    assert financials[0]["operating_cash_flow"] == won(11000 - 8684, 11000)
    assert financials[2]["net_income"] == won(10315 - 5035, 10315)


def test_a_malformed_dart_value_empties_financials_but_keeps_the_disclosures(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.reports[(Quarter(2026, 3), "CFS")][0]["thstrm_amount"] = "1.5e3"

    data: Data = read_stock(toss_connected()).json()

    assert data["financials"] == []
    assert data["missing"] == [{"item": "financials", "reason": "dart_failed"}]
    assert len(data["disclosures"]) == 4  # type: ignore[arg-type]


def test_without_bulk_holding_reports_only_titles_mark_the_largest_holder(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.forced_status, fake_dart.forced_path = "020", "/api/majorstock.json"

    data: Data = read_stock(toss_connected()).json()

    disclosures: list[Data] = data["disclosures"]  # type: ignore[assignment]
    assert len(disclosures) == 4
    assert not any(d["largest_holder_change"] for d in disclosures)
    assert data["missing"] == []


def test_failing_disclosures_leave_the_financials(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.forced_status, fake_dart.forced_path = "800", "/api/list.json"

    data: Data = read_stock(toss_connected()).json()

    assert len(data["financials"]) == 3  # type: ignore[arg-type]
    assert data["missing"] == [{"item": "disclosures", "reason": "dart_failed"}]


def test_disclosures_on_later_pages_are_read(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_dart: FakeDart
) -> None:
    fake_dart.page_size = 1

    data: Data = read_stock(toss_connected()).json()

    assert len(data["disclosures"]) == 4  # type: ignore[arg-type]
    pages: list[str] = [p["page_no"] for path, p in fake_dart.requests if p.get("pblntf_ty") == "D"]
    assert pages == ["1", "2"]


def test_corp_codes_are_downloaded_again_the_next_day(fake_dart: FakeDart) -> None:
    read_dart("068270", date(2026, 12, 11))
    read_dart("068270", date(2026, 12, 11))
    read_dart("068270", date(2026, 12, 12))

    assert fake_dart.paths().count("/api/corpCode.xml") == 2


def read_name(client: TestClient, stock_code: str = "068270") -> Data:
    with time_machine.travel(TODAY):
        return client.get(f"/api/stocks/{stock_code}/name").json()


def test_the_stock_name_comes_from_the_dart_corp_list(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    assert read_name(logged_in()) == {"name": "셀트리온", "missing": []}


def test_a_stock_not_in_the_corp_list_has_no_name_with_the_reason(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    assert read_name(logged_in(), "005930") == {
        "name": None,
        "missing": [{"item": "name", "reason": "not_in_dart"}],
    }


def test_without_a_dart_key_the_name_says_so(logged_in: Callable[..., TestClient]) -> None:
    assert read_name(logged_in())["missing"] == [{"item": "name", "reason": "no_dart_key"}]


@pytest.mark.parametrize("part", ["name", "dart", "flows"])
def test_parts_from_dart_and_naver_need_a_login_but_not_a_toss_key(
    logged_in: Callable[..., TestClient], client: TestClient, part: str
) -> None:
    assert client.get(f"/api/stocks/068270/{part}").status_code == 401
    assert logged_in().get(f"/api/stocks/068270/{part}").status_code == 200


FIRST: str = "ifrs-full_CurrentTradeReceivables"
SECOND: str = "dart_ShortTermTradeReceivable"
THIRD: str = "ifrs-full_TradeReceivables"
# 미수금 등이 섞인 매출채권및기타채권
FOURTH: str = "ifrs-full_TradeAndOtherCurrentReceivables"
LATEST: Quarter = Quarter(2026, 3)
PREVIOUS: Quarter = Quarter(2026, 2)
YEAR_AGO: Quarter = Quarter(2025, 3)


def set_receivables(fake_dart: FakeDart, balances: dict[Quarter, dict[str, int]]) -> None:
    """분기마다 매출채권 계정 → 잔액 (억 원)."""
    for quarter, by_account in balances.items():
        in_won: dict[str, int] = {name: value * EOK for name, value in by_account.items()}
        replace_receivables(fake_dart.reports[(quarter, "CFS")], in_won)


def shown_receivables(data: Data) -> list[tuple[object, object]]:
    """최근, 직전, 전년 같은 분기의 (매출채권, 기타채권 포함 여부)."""
    quarters: list[Data] = data["financials"]  # type: ignore[assignment]
    return [(q["receivables"], q.get("receivables_include_others")) for q in quarters]


@pytest.mark.parametrize(
    ("account_id", "include_others"),
    [(FIRST, False), (SECOND, False), (THIRD, False), (FOURTH, True)],
)
def test_receivables_are_found_under_each_of_the_four_accounts(
    logged_in: Callable[..., TestClient],
    fake_dart: FakeDart,
    account_id: str,
    include_others: bool,
) -> None:
    quarters: tuple[Quarter, ...] = (LATEST, PREVIOUS, YEAR_AGO)
    set_receivables(fake_dart, {quarter: {account_id: 229} for quarter in quarters})

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data) == [(won(229, 229), include_others)] * 3
    assert data["missing"] == []


def test_receivables_come_from_the_account_both_judged_quarters_have(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    both: dict[str, int] = {FIRST: 100, FOURTH: 150}
    set_receivables(fake_dart, {LATEST: both, PREVIOUS: both, YEAR_AGO: {FOURTH: 120}})

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data) == [
        (won(150, 150), True),
        (won(150, 150), True),
        (won(120, 120), True),
    ]


@pytest.mark.parametrize("empty", ["", "-"])
def test_an_account_without_an_amount_is_passed_over(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart, empty: str
) -> None:
    both: dict[str, int] = {FIRST: 90, FOURTH: 120}
    set_receivables(fake_dart, {LATEST: {FIRST: 0, FOURTH: 150}, YEAR_AGO: both})
    rows: list[Data] = fake_dart.reports[(LATEST, "CFS")]
    next(row for row in rows if row["account_id"] == FIRST)["thstrm_amount"] = empty

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data)[0] == (won(150, 150), True)


def test_the_earliest_shared_account_is_used_and_a_quarter_without_it_keeps_its_own(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    latest: dict[str, int] = {FIRST: 100, SECOND: 110, FOURTH: 150}
    set_receivables(
        fake_dart, {LATEST: latest, PREVIOUS: {FOURTH: 140}, YEAR_AGO: {SECOND: 80, FOURTH: 120}}
    )

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data) == [
        (won(110, 110), False),
        (won(140, 140), True),
        (won(80, 80), False),
    ]


def test_without_a_shared_account_each_quarter_shows_its_own_and_nothing_is_missing(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    set_receivables(
        fake_dart, {LATEST: {FOURTH: 150}, PREVIOUS: {FOURTH: 140}, YEAR_AGO: {FIRST: 90}}
    )

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data) == [
        (won(150, 150), True),
        (won(140, 140), True),
        (won(90, 90), False),
    ]
    assert data["missing"] == []


def test_loans_of_a_financial_company_are_not_receivables(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    set_receivables(fake_dart, {LATEST: {"ifrs-full_LoansAndReceivables": 900}})

    data: Data = read_stock(logged_in()).json()

    assert shown_receivables(data)[0] == (won(None, None), False)
    assert data["missing"] == [{"item": "financials.2026Q3.receivables", "reason": "not_in_report"}]


@pytest.mark.parametrize("preferred", ["068275", "06827K"])
def test_a_preferred_stock_takes_the_common_stocks_financials_and_disclosures(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart, preferred: str
) -> None:
    client: TestClient = logged_in()

    data: Data = read_stock(client, preferred).json()

    assert data == read_stock(client).json()
    assert len(data["financials"]) == 3  # type: ignore[arg-type]
    assert len(data["disclosures"]) == 4  # type: ignore[arg-type]
    assert data["missing"] == []


def test_a_preferred_stock_does_not_borrow_the_common_stocks_name(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart
) -> None:
    assert read_name(logged_in(), "068275") == {
        "name": None,
        "missing": [{"item": "name", "reason": "not_in_dart"}],
    }


@pytest.mark.parametrize("preferred", ["005935", "00680K"])
def test_a_preferred_stock_whose_common_stock_is_not_in_dart_says_so(
    logged_in: Callable[..., TestClient], fake_dart: FakeDart, preferred: str
) -> None:
    data: Data = read_stock(logged_in(), preferred).json()

    assert data["missing"] == [{"item": n, "reason": "not_in_dart"} for n in DART_ITEMS]
