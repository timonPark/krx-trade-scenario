"""테스트 안에서 띄우는 가짜 DART Open API 서버 (docs/dart-api.md).

고유번호 ZIP, 단일회사 전체 재무제표, 공시검색, 대량보유 상황보고를 흉내 낸다. 실제 DART 처럼 오류도
HTTP 200 이고 본문의 status 로 가른다. 틀린 키에는 010, 없는 자료에는 013 을 돌려준다.
받은 요청의 경로와 매개변수를 requests 에 쌓는다.
"""

import io
import json
import zipfile
from dataclasses import dataclass, field
from urllib.parse import SplitResult, parse_qsl, urlsplit

from krx_trade_scenario.collect.financials import REPORT_CODES, Quarter
from tests.fake_server import FakeReply, FakeRequest, json_reply

# 실제 키처럼 40자. 로그와 응답에 나오지 않는지 이 값으로 찾는다.
FAKE_DART_KEY: str = "fakedartkey0123456789abcdefghijklmnopqrs"
CELLTRION_CORP_CODE: str = "00413046"
CELLTRION: str = "068270"
LARGEST_HOLDER: str = "셀트리온홀딩스"
Pair = tuple[int, int]
NOT_FOUND: dict[str, object] = {"status": "013", "message": "조회된 데이타가 없습니다."}


def line(sj_div: str, account_id: str, now: int, added: int | None) -> dict[str, object]:
    """재무제표 한 줄. 금액은 실제처럼 원 단위 정수 문자열이다."""
    return {
        "sj_div": sj_div,
        "account_id": account_id,
        "account_nm": account_id,
        "thstrm_amount": str(now),
        "thstrm_add_amount": "" if added is None else str(added),
        "currency": "KRW",
    }


def income_line(
    quarter: Quarter, account_id: str, pair: Pair, sj_div: str = "IS"
) -> dict[str, object]:
    """손익 줄. 1~3분기는 (단독, 누적), 사업보고서는 연간 값 하나만 thstrm 에 있다."""
    if quarter.number == 4:
        return line(sj_div, account_id, pair[1], None)
    return line(sj_div, account_id, pair[0], pair[1])


def report_rows(
    quarter: Quarter,
    *,
    revenue: Pair,
    operating_income: Pair,
    net_income: Pair,
    receivables: int | None,
    operating_cash_flow: int,
    net_income_statement: str = "IS",
) -> list[dict[str, object]]:
    """보고서 하나의 줄. 손익은 (단독, 누적), 매출채권은 분기말 잔액, 현금흐름은 누적."""
    rows: list[dict[str, object]] = [
        income_line(quarter, "ifrs-full_Revenue", revenue),
        income_line(quarter, "dart_OperatingIncomeLoss", operating_income),
        income_line(quarter, "ifrs-full_ProfitLoss", net_income, net_income_statement),
        line("CF", "ifrs-full_CashFlowsFromUsedInOperatingActivities", operating_cash_flow, None),
        line("SCE", "ifrs-full_ProfitLoss", 999999, None),
    ]
    if receivables is not None:
        rows.append(line("BS", "ifrs-full_CurrentTradeReceivables", receivables, None))
    return rows


def replace_receivables(rows: list[dict[str, object]], balances: dict[str, int]) -> None:
    """보고서의 매출채권 줄(BS)을 계정 ID → 분기말 잔액으로 바꾼다."""
    rows[:] = [row for row in rows if row["sj_div"] != "BS"]
    rows += [line("BS", account_id, balance, None) for account_id, balance in balances.items()]


def holding(repror: str, day: str, rate: str) -> dict[str, object]:
    """대량보유 상황보고 하나 (majorstock.json 의 항목)."""
    return {"rcept_dt": day, "repror": repror, "stkrt": rate, "stkqy": "1,000"}


def disclosure(day: str, title: str, filer: str, number: str) -> dict[str, object]:
    """공시검색 항목 하나. 실제처럼 제목 뒤에 공백이 붙어 올 수 있다."""
    return {
        "corp_code": CELLTRION_CORP_CODE,
        "stock_code": CELLTRION,
        "report_nm": title,
        "rcept_no": number,
        "flr_nm": filer,
        "rcept_dt": day,
        "rm": "",
    }


# 보고서 하나의 값: 매출액, 영업이익, 당기순이익 (단독, 누적),
# 매출채권 잔액, 영업활동 현금흐름 누적.
Figures = tuple[Pair, Pair, Pair, int | None, int]
EOK: int = 100_000_000
# 2026-12-11 에 받을 수 있는 셀트리온 연결 보고서 다섯 개 (금액은 가짜, 단위는 억 원).
CELLTRION_FIGURES: dict[Quarter, Figures] = {
    Quarter(2026, 3): ((15755, 41142), (5252, 12989), (783, 7995), 22908, 8684),
    Quarter(2026, 2): ((13936, 25386), (4517, 7736), (3716, 7211), 22201, 6514),
    Quarter(2026, 1): ((11449, 11449), (3218, 3218), (3498, 3498), 19096, 2381),
    Quarter(2025, 3): ((10289, 28323), (3014, 6932), (3319, 5035), 14389, 5061),
    Quarter(2025, 2): ((9614, 18033), (2424, 3918), (1324, 1716), 13000, 3015),
}


def figure_rows(quarter: Quarter, figures: Figures, scale: int = 1) -> list[dict[str, object]]:
    """값 묶음으로 보고서 하나의 줄. scale 을 곱한다 (억 원 → 원)."""
    revenue, income, net, receivables, cash_flow = figures

    def times(pair: Pair) -> Pair:
        return (pair[0] * scale, pair[1] * scale)

    return report_rows(
        quarter,
        revenue=times(revenue),
        operating_income=times(income),
        net_income=times(net),
        receivables=None if receivables is None else receivables * scale,
        operating_cash_flow=cash_flow * scale,
    )


def celltrion_reports() -> dict[tuple[Quarter, str], list[dict[str, object]]]:
    return {(q, "CFS"): figure_rows(q, f, EOK) for q, f in CELLTRION_FIGURES.items()}


def celltrion_disclosures() -> dict[str, list[dict[str, object]]]:
    """공시 유형별 90일 공시 (2026-09-12 ~ 2026-12-11)."""
    return {
        "A": [disclosure("20261116", "분기보고서 (2026.09)", "셀트리온", "20260000000004")],
        "D": [
            disclosure(
                "20261113", "임원ㆍ주요주주특정증권등소유상황보고서", "장소용", "20260000000003"
            ),
            disclosure(
                "20261027", "주식등의대량보유상황보고서(일반)", LARGEST_HOLDER, "20260000000002"
            ),
        ],
        "I": [
            disclosure(
                "20261027",
                "[기재정정]연결재무제표기준영업(잠정)실적(공정공시)   ",
                "셀트리온",
                "20260000000001",
            )
        ],
    }


def receipt_number(quarter: Quarter) -> str:
    """보고서의 접수번호. 앞 8자리가 접수일: 분기말 다음 달 14일 (사업보고서는 석 달 뒤 14일)."""
    year, month = (
        (quarter.year + 1, 3) if quarter.number == 4 else (quarter.year, quarter.number * 3 + 2)
    )
    return f"{year}{month:02d}14000001"


def corp_code_zip(corps: list[tuple[str, str, str]]) -> bytes:
    """CORPCODE.xml 하나가 든 ZIP. 비상장사는 stock_code 가 공백이다."""
    items: str = "".join(
        f"<list><corp_code>{code}</corp_code><corp_name>{name}</corp_name>"
        f"<stock_code>{stock}</stock_code><modify_date>20260325</modify_date></list>"
        for code, stock, name in corps
    )
    buffer: io.BytesIO = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "CORPCODE.xml", f'<?xml version="1.0" encoding="UTF-8"?><result>{items}</result>'
        )
    return buffer.getvalue()


@dataclass
class FakeDart:
    """받아 줄 자료를 정해 두고, 받은 요청을 requests 에 (경로, 매개변수) 로 쌓는다."""

    corps: list[tuple[str, str, str]] = field(
        default_factory=lambda: [
            (CELLTRION_CORP_CODE, CELLTRION, "셀트리온"),
            ("00000001", " ", "비상장"),
        ]
    )
    reports: dict[tuple[Quarter, str], list[dict[str, object]]] = field(
        default_factory=celltrion_reports
    )
    disclosures: dict[str, list[dict[str, object]]] = field(default_factory=celltrion_disclosures)
    holdings: list[dict[str, object]] = field(
        default_factory=lambda: [
            holding("국민연금공단", "2025-10-01", "8.10"),
            holding(LARGEST_HOLDER, "2026-10-27", "29.80"),
        ]
    )
    # 정해 두면 JSON 요청에 이 status 로 답한다 ("020" 요청 제한 등).
    # forced_path 를 정하면 그 경로에만.
    forced_status: str | None = None
    forced_path: str | None = None
    # 분기 → 접수번호. 정해 두지 않은 분기는 receipt_number 로 만든다.
    receipts: dict[Quarter, str] = field(default_factory=dict)
    # 공시검색 한 쪽의 항목 수 (쪽 넘김을 만든다).
    page_size: int = 100
    requests: list[tuple[str, dict[str, str]]] = field(default_factory=list)
    base_url: str = ""

    def paths(self) -> list[str]:
        return [path for path, _ in self.requests]

    def reply(self, request: FakeRequest) -> FakeReply:
        parts: SplitResult = urlsplit(request.path)
        params: dict[str, str] = dict(parse_qsl(parts.query, keep_blank_values=True))
        self.requests.append((parts.path, params))
        if params.get("crtfc_key") != FAKE_DART_KEY:
            return self.refuse(parts.path, "010", "등록되지 않은 인증키입니다.")
        if self.forced_status is not None and self.forced_path in (None, parts.path):
            return self.refuse(parts.path, self.forced_status, "강제로 정한 응답")
        return self.answer(parts.path, params)

    def refuse(self, path: str, status: str, message: str) -> FakeReply:
        """실제 DART 처럼 HTTP 200 에 status. 고유번호(XML)는 XML 로 답한다."""
        if path.endswith(".xml"):
            body: str = f"<result><status>{status}</status><message>{message}</message></result>"
            return FakeReply(200, body.encode(), "application/xml")
        return json_reply(200, {"status": status, "message": message})

    def answer(self, path: str, params: dict[str, str]) -> FakeReply:
        if path == "/api/corpCode.xml":
            return FakeReply(200, corp_code_zip(self.corps), "application/x-msdownload")
        if path == "/api/fnlttSinglAcntAll.json":
            return self.answer_report(params)
        if path == "/api/list.json":
            return self.answer_list(params)
        if path == "/api/majorstock.json":
            return json_reply(
                200,
                {"status": "000", "message": "정상", "list": self.holdings}
                if self.holdings
                else NOT_FOUND,
            )
        return FakeReply(404, b"", "text/plain")

    def answer_report(self, params: dict[str, str]) -> FakeReply:
        if params.get("corp_code") != CELLTRION_CORP_CODE:
            return json_reply(200, NOT_FOUND)
        number: int = next(n for n, code in REPORT_CODES.items() if code == params["reprt_code"])
        rows: list[dict[str, object]] | None = self.reports.get(
            (Quarter(int(params["bsns_year"]), number), params["fs_div"])
        )
        if not rows:
            return json_reply(200, NOT_FOUND)
        quarter: Quarter = Quarter(int(params["bsns_year"]), number)
        receipt: str = self.receipts.get(quarter) or receipt_number(quarter)
        filed: list[dict[str, object]] = [{"rcept_no": receipt, **r} for r in rows]
        return json_reply(200, {"status": "000", "message": "정상", "list": filed})

    def answer_list(self, params: dict[str, str]) -> FakeReply:
        items: list[dict[str, object]] = self.disclosures.get(params.get("pblntf_ty", ""), [])
        if not items:
            return json_reply(200, NOT_FOUND)
        page: int = int(params.get("page_no", "1"))
        start: int = (page - 1) * self.page_size
        total_page: int = -(-len(items) // self.page_size)
        body: dict[str, object] = {
            "status": "000",
            "message": "정상",
            "page_no": page,
            "total_page": total_page,
            "list": items[start : start + self.page_size],
        }
        return FakeReply(200, json.dumps(body).encode(), "application/json")
