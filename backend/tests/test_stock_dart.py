"""종목 자료의 재무와 공시 (가짜 DART 서버, docs/dart-api.md)."""

import logging
from collections.abc import Callable
from datetime import date

import pytest
import time_machine
from fastapi.testclient import TestClient
from httpx import Response

from krx_trade_scenario.api.stock_dart import read_dart_data
from krx_trade_scenario.collect.financials import Quarter
from tests.fake_dart import EOK as FAKE_EOK
from tests.fake_dart import FAKE_DART_KEY, FakeDart, Figures, celltrion_reports, figure_rows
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
        {"item": "financials", "reason": "dart_failed"},
        {"item": "disclosures", "reason": "dart_failed"},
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
    fake_dart.forced_status, fake_dart.forced_path = "020", "/api/list.json"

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
    read_dart_data("068270", date(2026, 12, 11))
    read_dart_data("068270", date(2026, 12, 11))
    read_dart_data("068270", date(2026, 12, 12))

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
