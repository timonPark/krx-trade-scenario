"""과거 자료 캐시의 파일 쓰기와 읽기 (backend/.cache/backtest/).

종목마다 폴더 하나에 자료 종류마다 JSON 파일 하나를 둔다: candles(일봉), financials(분기 재무와
접수일), disclosures(공시), flows(수급). 맨 위에 stocks(고른 종목)와 failures(받지 못한 것)를 둔다.
파일은 끝까지 받은 뒤에만 쓴다. 임시 파일에 쓴 뒤 이름을 바꿔, 중간에 끊겨도 반쯤 쓴 파일이 남지
않는다. 그래서 파일이 있으면 그 종목의 그 자료는 다 받은 것이다.
"""

import json
import os
from dataclasses import asdict, dataclass, is_dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

from krx_trade_scenario.broker.toss import TossCandle
from krx_trade_scenario.collect.financials import (
    FIRST_RECEIVABLES_ACCOUNT,
    RECEIVABLES,
    Amount,
    QuarterFigures,
)
from krx_trade_scenario.collect.naver import Flow
from krx_trade_scenario.collect.stock_dart import DisclosureRecord
from krx_trade_scenario.config import REPO_ROOT

DEFAULT_CACHE_DIR: Path = REPO_ROOT / "backend" / ".cache" / "backtest"
DataKind = Literal["candles", "financials", "disclosures", "flows"]
DATA_KINDS: tuple[DataKind, ...] = ("candles", "financials", "disclosures", "flows")


@dataclass(frozen=True)
class FiledReport:
    """한 분기(2026Q3 처럼 쓴다)의 재무와 그 보고서의 접수일.

    하루씩 다시 돌릴 때 접수일 뒤에만 쓴다.
    """

    quarter: str
    filed_on: date
    figures: QuarterFigures


@dataclass(frozen=True)
class StockEntry:
    """모으기 대상으로 고른 종목과, 고를 때 잰 최근 20거래일 평균 거래대금(원)."""

    code: str
    name: str
    avg_trading_value: float


@dataclass(frozen=True)
class Failure:
    """받지 못한 것 하나. item 은 list(종목 목록), 자료 종류, 또는 stock(종목 전체)."""

    code: str
    name: str
    item: str
    reason: str


def to_plain(value: object) -> Any:
    """JSON 에 쓸 수 있는 값으로. 날짜는 ISO 글자, dataclass 는 dict 다."""
    if isinstance(value, date):
        return value.isoformat()
    if is_dataclass(value) and not isinstance(value, type):
        return to_plain(asdict(value))
    if isinstance(value, dict):
        return {key: to_plain(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [to_plain(item) for item in value]
    return value


def write_json_atomically(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(to_plain(value), ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, path)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def data_path(root: Path, code: str, kind: DataKind) -> Path:
    return root / code / f"{kind}.json"


def has_data(root: Path, code: str, kind: DataKind) -> bool:
    return data_path(root, code, kind).is_file()


def write_data(root: Path, code: str, kind: DataKind, value: object) -> None:
    write_json_atomically(data_path(root, code, kind), value)


def read_candles(root: Path, code: str) -> list[TossCandle]:
    """그 종목의 일봉, 오래된 날부터."""
    return [
        TossCandle(**{**row, "day": date.fromisoformat(row["day"])})
        for row in read_json(data_path(root, code, "candles"))
    ]


def receivables_by_account_in(row: dict[str, Any]) -> dict[str, int]:
    """매출채권 계정 → 잔액. 계정이 적히지 않은 줄은 첫째 계정만 찾던 때(#227 앞)에 모은 것이다."""
    if "receivables_by_account" in row:
        return row["receivables_by_account"]
    balance: int | None = row["values"].get(RECEIVABLES, {}).get("standalone")
    return {} if balance is None else {FIRST_RECEIVABLES_ACCOUNT: balance}


def to_filed_report(row: dict[str, Any]) -> FiledReport:
    figures: QuarterFigures = QuarterFigures(
        values={name: Amount(**amount) for name, amount in row["values"].items()},
        margin=(row["margin"][0], row["margin"][1]),
        missing=[(name, reason) for name, reason in row["missing"]],
        receivables_by_account=receivables_by_account_in(row),
    )
    return FiledReport(row["quarter"], date.fromisoformat(row["filed_on"]), figures)


def to_financials_row(report: FiledReport) -> dict[str, Any]:
    """캐시 파일의 한 줄. #115 가 쓴 모양(quarter, filed_on, values, margin, missing)을 지키고,
    receivables_by_account 를 더한다 (#227)."""
    return {"quarter": report.quarter, "filed_on": report.filed_on, **asdict(report.figures)}


def write_financials(root: Path, code: str, reports: list[FiledReport]) -> None:
    """financials 는 이 함수로만 쓴다. write_data 에 FiledReport 를 넘기면 모양이 달라진다."""
    write_data(root, code, "financials", [to_financials_row(r) for r in reports])


def read_financials(root: Path, code: str) -> list[FiledReport]:
    """그 종목의 분기 재무, 오래된 분기부터."""
    return [to_filed_report(row) for row in read_json(data_path(root, code, "financials"))]


def read_disclosures(root: Path, code: str) -> list[DisclosureRecord]:
    """그 종목의 공시, 최근 것부터."""
    return [
        DisclosureRecord(**{**row, "date": date.fromisoformat(row["date"])})
        for row in read_json(data_path(root, code, "disclosures"))
    ]


def read_flows(root: Path, code: str) -> list[Flow]:
    """그 종목의 외국인·기관 순매수, 오래된 날부터."""
    return [
        Flow(**{**row, "day": date.fromisoformat(row["day"])})
        for row in read_json(data_path(root, code, "flows"))
    ]


def write_stocks(root: Path, stocks: list[StockEntry]) -> None:
    write_json_atomically(root / "stocks.json", stocks)


def read_stocks(root: Path) -> list[StockEntry]:
    """고른 종목. 모으기를 한 번도 끝내지 않았으면 빈 목록."""
    path: Path = root / "stocks.json"
    return [StockEntry(**row) for row in read_json(path)] if path.is_file() else []


def write_failures(root: Path, failures: list[Failure]) -> None:
    write_json_atomically(root / "failures.json", failures)


def read_failures(root: Path) -> list[Failure]:
    path: Path = root / "failures.json"
    return [Failure(**row) for row in read_json(path)] if path.is_file() else []
