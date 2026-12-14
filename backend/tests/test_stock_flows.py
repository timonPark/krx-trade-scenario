"""종목 자료의 외국인·기관 수급 (가짜 네이버 서버, docs/naver-api.md)."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from tests.fake_naver import CELLTRION, FakeNaver, celltrion_flows
from tests.fake_toss import FakeToss

Data = dict[str, object]


def read_stock(client: TestClient, stock_code: str = CELLTRION) -> Data:
    return client.get(f"/api/stocks/{stock_code}/flows").json()


def flow_missing(data: Data) -> list[dict[str, str]]:
    items: list[dict[str, str]] = data["missing"]  # type: ignore[assignment]
    return [item for item in items if item["item"] == "flows"]


def test_twenty_trading_days_of_foreign_and_institution_net_buying_oldest_first(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    data: Data = read_stock(toss_connected())

    flows: list[Data] = data["flows"]  # type: ignore[assignment]
    assert len(flows) == 20
    assert flows[-1] == {"date": "2026-12-11", "foreign_net": 1000, "institution_net": -100}
    assert flows[0] == {"date": "2026-11-16", "foreign_net": 20000, "institution_net": -2000}
    assert flow_missing(data) == []
    assert fake_naver.requests[0].path == f"/api/stock/{CELLTRION}/trend?pageSize=20"
    assert fake_naver.requests[0].headers["user-agent"] == "Mozilla/5.0"


def test_a_missing_field_empties_flows_and_keeps_the_other_items(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    rows: list[Data] = celltrion_flows()
    del rows[3]["organPureBuyQuant"]
    fake_naver.stocks[CELLTRION] = rows
    client: TestClient = toss_connected()

    data: Data = read_stock(client)

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_changed"}]
    assert client.get(f"/api/stocks/{CELLTRION}/price").json()["price"] is not None
    assert len(client.get(f"/api/stocks/{CELLTRION}/daily").json()["daily"]) > 0


def test_an_unreadable_number_is_a_changed_shape_not_zero(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    rows: list[Data] = celltrion_flows()
    rows[0]["foreignerPureBuyQuant"] = "-"
    fake_naver.stocks[CELLTRION] = rows

    data: Data = read_stock(toss_connected())

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_changed"}]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("foreignerPureBuyQuant", "1,2,3"),
        ("foreignerPureBuyQuant", "1_000"),
        ("organPureBuyQuant", " 100"),
        ("organPureBuyQuant", 100),
        ("bizdate", "2026111"),  # 2026-11-01 로 읽힐 수 있는 7자리
        ("bizdate", 20261211),
        ("itemCode", "005930"),
    ],
)
def test_a_value_in_an_unexpected_shape_is_a_changed_shape(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_naver: FakeNaver,
    field: str,
    value: object,
) -> None:
    rows: list[Data] = celltrion_flows()
    rows[2][field] = value
    fake_naver.stocks[CELLTRION] = rows

    data: Data = read_stock(toss_connected())

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_changed"}]


@pytest.mark.parametrize("body", [{"result": []}, [None], b"<html>", [1, 2]])
def test_a_body_in_an_unexpected_shape_is_a_changed_shape(
    toss_connected: Callable[..., TestClient],
    fake_toss: FakeToss,
    fake_naver: FakeNaver,
    body: object,
) -> None:
    fake_naver.stocks[CELLTRION] = body

    data: Data = read_stock(toss_connected())

    assert flow_missing(data) == [{"item": "flows", "reason": "naver_changed"}]


def test_the_same_day_twice_is_a_changed_shape(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    rows: list[Data] = celltrion_flows()
    rows[1]["bizdate"] = rows[0]["bizdate"]
    fake_naver.stocks[CELLTRION] = rows

    data: Data = read_stock(toss_connected())

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_changed"}]


def test_fewer_than_twenty_days_come_as_they_are(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    fake_naver.stocks[CELLTRION] = celltrion_flows(3)

    data: Data = read_stock(toss_connected())

    assert len(data["flows"]) == 3  # type: ignore[arg-type]
    assert flow_missing(data) == []


def test_unreachable_naver_empties_flows_with_the_reason(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss
) -> None:
    data: Data = read_stock(toss_connected())

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_unreachable"}]


def test_an_empty_list_means_no_data(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    fake_naver.stocks[CELLTRION] = []

    data: Data = read_stock(toss_connected())

    assert data["flows"] == []
    assert flow_missing(data) == [{"item": "flows", "reason": "naver_no_data"}]


def test_a_refused_request_is_a_failure(
    toss_connected: Callable[..., TestClient], fake_toss: FakeToss, fake_naver: FakeNaver
) -> None:
    fake_naver.status = 400

    data: Data = read_stock(toss_connected())

    assert flow_missing(data) == [{"item": "flows", "reason": "naver_failed"}]
