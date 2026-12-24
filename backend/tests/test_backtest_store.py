"""과거 자료 캐시: 쓴 것을 같은 값으로 읽고, 반쯤 쓴 파일을 남기지 않는다."""

from datetime import date
from pathlib import Path

import pytest

from krx_trade_scenario.backtest import store
from krx_trade_scenario.backtest.store import Failure, FiledReport, StockEntry
from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import Amount, QuarterFigures
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord

CODE: str = "068270"


REPORT: FiledReport = FiledReport(
    "2021Q3",
    date(2021, 11, 15),
    QuarterFigures(
        {"revenue": Amount(10, 30), "receivables": Amount(None, None)},
        (12.5, None),
        [("receivables", "not_in_report")],
        {},
    ),
)
# #115 가 쓴 financials.json 의 한 줄 모양
WRITTEN_ROW: dict[str, object] = {
    "quarter": "2021Q3",
    "filed_on": "2021-11-15",
    "values": {
        "revenue": {"standalone": 10, "cumulative": 30},
        "receivables": {"standalone": None, "cumulative": None},
    },
    "margin": [12.5, None],
    "missing": [["receivables", "not_in_report"]],
}


def test_candles_read_back_as_written(tmp_path: Path) -> None:
    candles: list[TossCandle] = [TossCandle(date(2021, 12, 16), 1, 3, 1, 2, 100)]
    store.write_data(tmp_path, CODE, "candles", candles)

    assert store.read_candles(tmp_path, CODE) == candles


def test_financials_read_back_with_the_filing_day(tmp_path: Path) -> None:
    store.write_financials(tmp_path, CODE, [REPORT])

    assert store.read_financials(tmp_path, CODE) == [REPORT]


def test_financials_keep_the_collected_shape_and_add_the_receivables_accounts(
    tmp_path: Path,
) -> None:
    store.write_financials(tmp_path, CODE, [REPORT])

    assert store.read_json(tmp_path / CODE / "financials.json") == [
        {**WRITTEN_ROW, "receivables_by_account": {}}
    ]


def test_receivables_accounts_read_back_as_written(tmp_path: Path) -> None:
    accounts: dict[str, int] = {
        "dart_ShortTermTradeReceivable": 7,
        "ifrs-full_TradeAndOtherCurrentReceivables": 9,
    }
    figures: QuarterFigures = QuarterFigures(
        {"receivables": Amount(7, 7)}, (None, None), [], accounts
    )
    report: FiledReport = FiledReport("2021Q3", date(2021, 11, 15), figures)
    store.write_financials(tmp_path, CODE, [report])

    assert store.read_financials(tmp_path, CODE) == [report]


def test_receivables_collected_before_accounts_were_written_are_the_first_account(
    tmp_path: Path,
) -> None:
    old: dict[str, object] = {
        **WRITTEN_ROW,
        "values": {"receivables": {"standalone": 7, "cumulative": 7}},
        "missing": [],
    }
    store.write_data(tmp_path, CODE, "financials", [old])

    figures: QuarterFigures = store.read_financials(tmp_path, CODE)[0].figures
    assert figures.receivables_by_account == {"ifrs-full_CurrentTradeReceivables": 7}


def test_financials_already_collected_read_as_filed_reports(tmp_path: Path) -> None:
    store.write_data(tmp_path, CODE, "financials", [WRITTEN_ROW])

    assert store.read_financials(tmp_path, CODE) == [REPORT]


def test_disclosures_and_flows_read_back_as_written(tmp_path: Path) -> None:
    disclosures: list[DisclosureRecord] = [
        DisclosureRecord(date(2021, 11, 15), "분기보고서 (2021.09)", "정기공시", False)
    ]
    flows: list[Flow] = [Flow(date(2021, 12, 16), -5, 7)]
    store.write_data(tmp_path, CODE, "disclosures", disclosures)
    store.write_data(tmp_path, CODE, "flows", flows)

    assert store.read_disclosures(tmp_path, CODE) == disclosures
    assert store.read_flows(tmp_path, CODE) == flows


def test_lists_read_back_and_are_empty_before_the_first_run(tmp_path: Path) -> None:
    assert store.read_stocks(tmp_path) == [] and store.read_failures(tmp_path) == []

    store.write_stocks(tmp_path, [StockEntry(CODE, "셀트리온", 1.5e10)])
    store.write_failures(tmp_path, [Failure("005930", "삼성전자", "flows", "naver_changed")])

    assert store.read_stocks(tmp_path) == [StockEntry(CODE, "셀트리온", 1.5e10)]
    assert store.read_failures(tmp_path)[0].reason == "naver_changed"


def test_written_file_leaves_no_temporary_file(tmp_path: Path) -> None:
    store.write_data(tmp_path, CODE, "flows", [])

    assert store.has_data(tmp_path, CODE, "flows")
    assert [p.name for p in (tmp_path / CODE).iterdir()] == ["flows.json"]


def test_a_write_cut_off_before_the_rename_leaves_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def cut_off(source: object, target: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(store.os, "replace", cut_off)

    with pytest.raises(KeyboardInterrupt):
        store.write_data(tmp_path, CODE, "flows", [])

    assert not store.has_data(tmp_path, CODE, "flows")
