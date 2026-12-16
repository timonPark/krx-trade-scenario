"""테스트 안에서 띄우는 가짜 네이버 증권 수급 서버 (docs/naver-api.md).

`GET /api/stock/{종목코드}/trend?pageSize=N` 에 최근 날부터 N 줄을 돌려준다. 숫자는 실제처럼
쉼표와 부호가 붙은 문자열이다. 받은 요청을 requests 에 쌓는다.
"""

import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from urllib.parse import SplitResult, parse_qsl, urlsplit

from tests.fake_server import FakeReply, FakeRequest

CELLTRION: str = "068270"
FIRST_DAY: date = date(2026, 12, 11)


def signed(value: int) -> str:
    """44749 → "+44,749", -6159 → "-6,159", 0 → "0"."""
    return f"{value:+,}" if value else "0"


def flow_row(day: date, foreign: int, institution: int, code: str = CELLTRION) -> dict[str, object]:
    return {
        "itemCode": code,
        "bizdate": day.strftime("%Y%m%d"),
        "foreignerPureBuyQuant": signed(foreign),
        "foreignerHoldRatio": "26.35%",
        "organPureBuyQuant": signed(institution),
        "individualPureBuyQuant": signed(-foreign - institution),
        "closePrice": "218,500",
        "accumulatedTradingVolume": "408,809",
    }


def trading_days(count: int, first: date = FIRST_DAY) -> list[date]:
    """first 부터 거꾸로 평일 count 개, 최근 날부터."""
    days: list[date] = []
    day: date = first
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return days


def celltrion_flows(count: int = 60) -> list[dict[str, object]]:
    """최근 날부터 count 줄. i 번째 날의 외국인은 (i+1)*1000 주, 기관은 -(i+1)*100 주."""
    return [
        flow_row(day, (i + 1) * 1000, -(i + 1) * 100) for i, day in enumerate(trading_days(count))
    ]


@dataclass
class FakeNaver:
    base_url: str = ""
    # 종목코드 → 최근 날부터의 줄. 없는 종목은 실제처럼 200 에 빈 배열이다.
    # 줄 목록이 아닌 값을 넣으면 모양이 바뀐 응답으로 그대로 돌려준다.
    # bytes 는 JSON 이 아닌 본문(HTML 오류 쪽 등)이다.
    stocks: dict[str, object] = field(default_factory=lambda: {CELLTRION: celltrion_flows()})
    # 시가총액 목록: 시장 → 항목 (itemCode, stockName, stockEndType). 한 쪽은 list_page_size 개.
    listed: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    list_page_size: int = 100
    # 켜면 bizdate 를 무시하고 늘 최근 쪽을 준다 (같은 쪽을 되풀이하는 응답).
    ignores_bizdate: bool = False
    # 설정하면 이 상태 코드에 빈 본문을 돌려준다.
    status: int | None = None
    requests: list[FakeRequest] = field(default_factory=list)

    def reply(self, request: FakeRequest) -> FakeReply:
        self.requests.append(request)
        if self.status is not None:
            return FakeReply(self.status, b"", "application/json")
        parts: SplitResult = urlsplit(request.path)
        params: dict[str, str] = dict(parse_qsl(parts.query))
        if parts.path.startswith("/api/stocks/marketValue/"):
            return self.answer_listed(parts.path.rsplit("/", 1)[1], params)
        stock_code: str = parts.path.removeprefix("/api/stock/").removesuffix("/trend")
        rows: object = self.stocks.get(stock_code, [])
        if isinstance(rows, bytes):
            return FakeReply(200, rows, "text/html")
        body: object = rows if not isinstance(rows, list) else self.flow_page(rows, params)
        return FakeReply(200, json.dumps(body).encode(), "application/json;charset=UTF-8")

    def flow_page(self, rows: list[object], params: dict[str, str]) -> list[object]:
        """실제처럼 bizdate 가 있으면 그날 앞의 줄부터 pageSize 개 (최근 날부터)."""
        bizdate: str | None = None if self.ignores_bizdate else params.get("bizdate")
        older: list[object] = [
            r
            for r in rows
            if bizdate is None or (isinstance(r, dict) and str(r.get("bizdate")) < bizdate)
        ]
        return older[: int(params.get("pageSize", "10"))]

    def answer_listed(self, market: str, params: dict[str, str]) -> FakeReply:
        items: list[dict[str, str]] = self.listed.get(market, [])
        size: int = min(int(params.get("pageSize", "20")), self.list_page_size)
        start: int = (int(params.get("page", "1")) - 1) * size
        body: dict[str, object] = {"stocks": items[start : start + size], "totalCount": len(items)}
        return FakeReply(200, json.dumps(body).encode(), "application/json;charset=UTF-8")
