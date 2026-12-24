"""DART Open API 클라이언트: 고유번호, 분기 재무제표, 공시검색, 대량보유 상황보고.

docs/dart-api.md 를 따른다.

키는 요청 주소의 crtfc_key 에 실린다. 그래서 outbound.call 로만 부르고(요청 로그를 막고, 닿지 못하면
주소 없는 예외), 응답의 request.url 은 어디에도 남기지 않는다. 오류도 HTTP 200 이고 본문의 status 로
가른다. 013(자료 없음)은 실패가 아니라 None 이다.
"""

import io
import re
import threading
import zipfile
from dataclasses import dataclass
from datetime import date
from typing import Literal
from urllib.parse import urlencode
from xml.etree import ElementTree

import httpx

from krx_trade_scenario.collect.financials import REPORT_CODES, Quarter, Row
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import ServiceRefused, Unreachable, call

DartFailure = Literal[
    "no_dart_key", "dart_unreachable", "dart_key_refused", "dart_limit", "dart_failed"
]
NO_DATA_STATUSES: frozenset[str] = frozenset({"013", "014"})
KEY_REFUSED_STATUSES: frozenset[str] = frozenset({"010", "011", "012", "901"})
# 요청 제한을 넘었다 (docs/dart-api.md 7절).
LIMIT_STATUS: str = "020"
# 공시 유형 (list.json 의 pblntf_ty). 응답이 종류를 주지 않아 유형마다 따로 부른다.
DISCLOSURE_KINDS: dict[str, str] = {
    "A": "정기공시",
    "B": "주요사항보고",
    "C": "발행공시",
    "D": "지분공시",
    "E": "기타공시",
    "F": "외부감사관련",
    "G": "펀드공시",
    "H": "자산유동화",
    "I": "거래소공시",
    "J": "공정위공시",
}
PAGE_COUNT: int = 100


def reason_for_status(status: str) -> DartFailure:
    if status == LIMIT_STATUS:
        return "dart_limit"
    return "dart_key_refused" if status in KEY_REFUSED_STATUSES else "dart_failed"


def request_dart(path: str, params: dict[str, str]) -> httpx.Response:
    """키를 실어 GET 하나. 키가 없으면 부르지 않는다."""
    key: str | None = get_settings().usable_dart_key
    if key is None:
        raise ServiceRefused("dart", "no_dart_key")
    query: str = urlencode({"crtfc_key": key, **params})
    try:
        response: httpx.Response = call("GET", f"{get_settings().dart_base_url}/api/{path}?{query}")
    except Unreachable:
        raise ServiceRefused("dart", "dart_unreachable") from None
    if response.status_code != 200:
        raise ServiceRefused("dart", "dart_failed")
    return response


def read_dart_json(path: str, params: dict[str, str]) -> dict[str, object] | None:
    """status 000 이면 본문, 013·014(자료 없음)면 None, 그 밖은 ServiceRefused."""
    try:
        body: object = request_dart(path, params).json()
    except ValueError:
        raise ServiceRefused("dart", "dart_failed") from None
    if not isinstance(body, dict):
        raise ServiceRefused("dart", "dart_failed")
    status: str = str(body.get("status"))
    if status in NO_DATA_STATUSES:
        return None
    if status != "000":
        raise ServiceRefused("dart", reason_for_status(status))
    return body


def rows_in(body: dict[str, object] | None) -> list[Row]:
    rows: object = body.get("list") if body else None
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def status_in_xml(content: bytes) -> str:
    """ZIP 대신 온 XML 오류의 status. 읽지 못하면 빈 문자열."""
    found: re.Match[bytes] | None = re.search(rb"<status>(\d+)</status>", content)
    return found.group(1).decode() if found else ""


@dataclass(frozen=True)
class Corp:
    """DART 회사 목록의 한 회사: 고유번호와 회사 이름."""

    code: str
    name: str


def read_corp_codes(content: bytes) -> dict[str, Corp]:
    """CORPCODE.xml 의 상장사만: 종목코드 → 회사."""
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        root: ElementTree.Element = ElementTree.fromstring(archive.read(archive.namelist()[0]))
    corps: dict[str, Corp] = {}
    for item in root.iter("list"):
        stock: str = (item.findtext("stock_code") or "").strip()
        if stock:
            code: str = (item.findtext("corp_code") or "").strip()
            corps[stock] = Corp(code=code, name=(item.findtext("corp_name") or "").strip())
    return corps


def download_corp_codes() -> dict[str, Corp]:
    content: bytes = request_dart("corpCode.xml", {}).content
    try:
        return read_corp_codes(content)
    except (zipfile.BadZipFile, ElementTree.ParseError, IndexError):
        raise ServiceRefused("dart", reason_for_status(status_in_xml(content))) from None


# 고유번호 목록(약 3.6MB)은 받은 날과 함께 메모리에 두고 하루 한 번 새로 받는다.
_corp_codes: dict[str, Corp] = {}
_corp_codes_day: date | None = None
_corp_codes_lock: threading.Lock = threading.Lock()


def corp_of(stock_code: str, today: date) -> Corp | None:
    """종목코드의 DART 회사(고유번호와 이름). DART 에 없는 종목이면 None."""
    global _corp_codes, _corp_codes_day
    with _corp_codes_lock:
        if _corp_codes_day != today:
            _corp_codes = download_corp_codes()
            _corp_codes_day = today
        return _corp_codes.get(stock_code)


def common_stock_code(stock_code: str) -> str:
    """우선주(끝자리가 0 이 아님)와 같은 회사의 보통주 코드: 005935 → 005930, 00680K → 006800."""
    return f"{stock_code[:-1]}0"


def filing_corp_of(stock_code: str, today: date) -> Corp | None:
    """그 종목의 재무와 공시를 내는 회사. 보통주도 회사 목록에 없으면 None.

    회사 목록에는 회사마다 보통주 코드 하나만 있어, 우선주는 보통주로 찾는다 (docs/dart-api.md 4절).
    """
    return corp_of(stock_code, today) or corp_of(common_stock_code(stock_code), today)


def forget_corp_codes() -> None:
    """테스트가 날마다 새로 받는 것을 흉내 낼 때 쓴다."""
    global _corp_codes_day
    with _corp_codes_lock:
        _corp_codes_day = None


def fetch_report(corp_code: str, quarter: Quarter, fs_div: str) -> list[Row] | None:
    """그 분기 보고서의 재무제표 줄. 보고서가 없으면 None."""
    params: dict[str, str] = {
        "corp_code": corp_code,
        "bsns_year": str(quarter.year),
        "reprt_code": REPORT_CODES[quarter.number],
        "fs_div": fs_div,
    }
    body: dict[str, object] | None = read_dart_json("fnlttSinglAcntAll.json", params)
    return rows_in(body) if body is not None else None


def disclosure_page(
    corp_code: str, kind: str, since: date, until: date, page: int
) -> dict[str, object] | None:
    params: dict[str, str] = {
        "corp_code": corp_code,
        "bgn_de": since.strftime("%Y%m%d"),
        "end_de": until.strftime("%Y%m%d"),
        "pblntf_ty": kind,
        "page_no": str(page),
        "page_count": str(PAGE_COUNT),
    }
    return read_dart_json("list.json", params)


def fetch_disclosures_of_kind(corp_code: str, kind: str, since: date, until: date) -> list[Row]:
    """한 공시 유형의 기간 안 공시. total_page 까지 쪽을 이어 받는다."""
    found: list[Row] = []
    page: int = 1
    while True:
        body: dict[str, object] | None = disclosure_page(corp_code, kind, since, until, page)
        found += rows_in(body)
        if body is None or page >= int(str(body.get("total_page") or 1)):
            return found
        page += 1


def fetch_major_holdings(corp_code: str) -> list[Row]:
    """대량보유 상황보고 전부 (오래된 것부터). 없으면 빈 목록."""
    return rows_in(read_dart_json("majorstock.json", {"corp_code": corp_code}))
