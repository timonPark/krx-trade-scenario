"""테스트 안에서 띄우는 가짜 토스증권 Open API 서버. 토큰 발급, 계좌 목록, 현재가, 일봉, 매수 가능
금액을 흉내 낸다.

요청·응답의 모양은 docs/toss-api.md 를 따른다. 틀린 키에는 401 invalid_client 를 돌려주고,
ip_refused_at 으로 토큰 발급이나 계좌 목록에서의 IP 거부를, accounts 를 비우면 계좌가 없는 경우를
만든다. 실제 토스처럼 토큰은 키마다 하나만 유효하다: 새로 받으면 앞의 토큰은 token-revoked 다.
받은 요청의 경로(매개변수 뺌)를 모은다.
"""

import threading
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from urllib.parse import parse_qs, urlsplit

from tests.fake_server import FakeReply, FakeRequest, json_reply, text_reply

FAKE_CLIENT_ID: str = "tsck_live_fake-client-id-for-tests"
FAKE_CLIENT_SECRET: str = "fake-client-secret-for-tests-0123"
FAKE_ACCESS_TOKEN: str = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmYWtlIn0.ZmFrZS1zaWduYXR1cmU"
# 같은 가짜 서버가 공인 IP 를 알려 주는 바깥 서비스(GET /ip, 평문 본문)도 흉내 낸다.
FAKE_PUBLIC_IP: str = "203.0.113.7"
PUBLIC_IP_PATH: str = "/ip"
# 토스의 조회 경로. 이 저장소의 테스트가 부르는 토스 경로는 이것뿐이다 (주문 API 는 없다).
TOSS_READ_PATHS: frozenset[str] = frozenset(
    {
        "/oauth2/token",
        "/api/v1/accounts",
        "/api/v1/prices",
        "/api/v1/stocks",
        "/api/v1/candles",
        "/api/v1/buying-power",
    }
)
# 가짜 일봉의 마지막 끝난 날과, 진행 중인 오늘 봉의 날짜와 종가 (끝난 봉과 섞이면 보이게 튀는 값).
LAST_CLOSED_DAY: date = date(2026, 12, 10)
TODAY: date = date(2026, 12, 11)
TODAY_CLOSE: int = 999000
FAKE_PRICE: str = "100000"
FAKE_PRICE_AT: str = "2026-12-11T10:15:00.000+09:00"
FAKE_BUYING_POWER: str = "3000000"
FIRST_ACCOUNT_NO: str = "12345678901"
SECOND_ACCOUNT_NO: str = "98765432109"
# 붙잡아 둔 일봉 답을 기다리는 최대 시간. 바깥 호출의 시간 제한(10초)보다 짧다.
HOLD_SECONDS: float = 5.0
TossAnswer = tuple[int, dict[str, object]]


def open_gate() -> threading.Event:
    gate: threading.Event = threading.Event()
    gate.set()
    return gate


def toss_account(account_no: str, seq: int, kind: str = "BROKERAGE") -> dict[str, object]:
    return {"accountNo": account_no, "accountSeq": seq, "accountType": kind}


def trading_days_back(last: date, count: int) -> list[date]:
    """last 부터 거꾸로 주말을 뺀 count 일. 오래된 것부터."""
    days: list[date] = []
    day: date = last
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day -= timedelta(days=1)
    return days[::-1]


def fake_close(index: int) -> int:
    """오래된 것부터 index 번째 끝난 봉의 종가. 오르내림이 있어 지표가 모두 값이 있다."""
    return 100000 + (index % 10) * 500 - (index % 3) * 700


def toss_candle(day: date, close: int, volume: int) -> dict[str, str]:
    return {
        "timestamp": f"{day.isoformat()}T00:00:00.000+09:00",
        "openPrice": str(close - 200),
        "highPrice": str(close + 1000),
        "lowPrice": str(close - 1000),
        "closePrice": str(close),
        "volume": str(volume),
        "currency": "KRW",
    }


def closed_fake_candles(count: int, last: date = LAST_CLOSED_DAY) -> list[dict[str, str]]:
    """끝난 가짜 일봉 count 개 (last 까지). 오래된 것부터."""
    days: list[date] = trading_days_back(last, count)
    return [toss_candle(day, fake_close(i), 10000 + i) for i, day in enumerate(days)]


def toss_error(code: str, message: str) -> dict[str, object]:
    return {"error": {"requestId": "fake-request-id", "code": code, "message": message}}


@dataclass
class FakeToss:
    """받아 주는 키와 계좌 목록을 정해 두고, 받은 요청의 경로를 paths 에 쌓는다."""

    valid_keys: set[tuple[str, str]] = field(
        default_factory=lambda: {(FAKE_CLIENT_ID, FAKE_CLIENT_SECRET)}
    )
    accounts: list[dict[str, object]] = field(
        default_factory=lambda: [toss_account(FIRST_ACCOUNT_NO, 1)]
    )
    # "token" 이면 토큰 발급에서, "accounts" 면 계좌 목록에서 이 PC 의 IP 를 거부한다.
    ip_refused_at: str | None = None
    # 정해 두면 공인 IP 말고 모든 요청에 이 상태 코드로 답한다 (429, 500 같은 드문 응답을 만든다).
    forced_status: int | None = None
    # 켜면 실제 토스처럼 계좌 목록을 초당 1회만 받고, 넘으면 429 를 돌려준다.
    accounts_rate_limited: bool = False
    last_accounts_call: float = 0.0
    # 공인 IP 서비스가 돌려줄 본문. None 이면 500 으로 답한다.
    public_ip: str | None = FAKE_PUBLIC_IP
    # 정해 두면 현재가에만 이 상태 코드와 오류 코드로 답한다.
    price_failure: tuple[int, str] | None = None
    # 정해 두면 현재가 200 응답의 result 를 이것으로 바꾼다 (비었거나 모양이 틀린 응답).
    price_result: list[dict[str, object]] | None = None
    # 종목 정보의 이름. 여기 없는 종목은 실제처럼 200 에 빈 배열이다. 정해 두면 실패로 답한다.
    stock_names: dict[str, str] = field(default_factory=lambda: {"068270": "셀트리온"})
    stocks_failure: tuple[int, str] | None = None
    # 일봉: 돌려줄 개수(오늘 봉 포함), 진행 중인 오늘 봉을 맨 앞에 넣을지, 정해 두면 일봉의 실패.
    candle_count: int = 200
    with_today_candle: bool = False
    candle_failure: tuple[int, str] | None = None
    # 켜면 일봉의 종가를 숫자가 아닌 글자로 보낸다 (모양이 틀린 응답).
    candles_broken: bool = False
    # clear() 하면 일봉의 답을 붙잡아 두고, set() 하면 놓는다 (판정이 오래 걸리는 경우).
    candle_gate: threading.Event = field(default_factory=open_gate)
    # 매수 가능 금액 200 응답의 cashBuyingPower. 정해 두면 그 상태 코드와 오류 코드로 답한다.
    buying_power: str = FAKE_BUYING_POWER
    buying_power_failure: tuple[int, str] | None = None
    # 매수 가능 금액을 부른 (토큰의 주인 client_id, X-Tossinvest-Account) 를 차례로 쌓는다.
    buying_power_callers: list[tuple[str, str]] = field(default_factory=list)
    # 정해 두면 일봉을 종목마다 이것으로 답한다 (오래된 것부터). 실제처럼 before 이하에서 count 개를
    # 최신부터 주고, 남은 앞 봉이 있으면 nextBefore 에 그 날을 싣는다.
    # 없는 종목은 404 stock-not-found.
    histories: dict[str, list[dict[str, str]]] | None = None
    # 종목 → 이 수만큼 일봉을 답한 뒤로는 500 (이어 받는 도중의 실패).
    history_fail_after: dict[str, int] = field(default_factory=dict)
    # 켜면 nextBefore 에 받은 것 가운데 가장 오래된 날을 싣는다 (다음 쪽과 하루 겹친다).
    overlapping_pages: bool = False
    # 일봉 요청의 매개변수를 차례로 쌓는다.
    candle_queries: list[dict[str, str]] = field(default_factory=list)
    # 받은 요청의 경로별 마지막 매개변수.
    queries: dict[str, str] = field(default_factory=dict)
    paths: list[str] = field(default_factory=list)
    base_url: str = ""
    # 키마다 지금 유효한 토큰, 받은 토큰의 주인(client_id), 무효가 된 토큰과 그 이유.
    live_tokens: dict[str, str] = field(default_factory=dict)
    token_owners: dict[str, str] = field(default_factory=dict)
    dead_tokens: dict[str, str] = field(default_factory=dict)
    # 현재가를 부른 토큰의 주인(client_id)을 차례로 쌓는다.
    price_callers: list[str] = field(default_factory=list)
    # 종목 정보를 부른 토큰의 주인(client_id)을 차례로 쌓는다.
    stocks_callers: list[str] = field(default_factory=list)

    def issue_token(self, client_id: str) -> str:
        """새 토큰을 만들고, 그 키의 앞 토큰은 token-revoked 로 만든다."""
        token: str = f"{FAKE_ACCESS_TOKEN}.{len(self.token_owners) + 1}"
        if client_id in self.live_tokens:
            self.dead_tokens[self.live_tokens[client_id]] = "token-revoked"
        self.live_tokens[client_id] = token
        self.token_owners[token] = client_id
        return token

    def expire_tokens(self) -> None:
        """지금 유효한 토큰을 모두 만료시킨다 (401 expired-token)."""
        for token in self.live_tokens.values():
            self.dead_tokens[token] = "expired-token"
        self.live_tokens = {}

    def token_count(self) -> int:
        return self.paths.count("/oauth2/token")

    def refuse_token(self, authorization: str) -> TossAnswer | None:
        """토큰이 유효하지 않으면 401 응답, 유효하면 None."""
        token: str = authorization.removeprefix("Bearer ")
        if token in self.dead_tokens:
            return 401, toss_error(self.dead_tokens[token], "토큰을 다시 받아 주세요.")
        if token not in self.token_owners:
            return 401, toss_error("invalid-token", "유효하지 않은 토큰입니다.")
        return None

    def answer_token(self, form: dict[str, str]) -> TossAnswer:
        if self.ip_refused_at == "token":
            return 403, {"error": "access_denied", "error_description": "IP not allowed"}
        if (form.get("client_id", ""), form.get("client_secret", "")) not in self.valid_keys:
            return 401, {
                "error": "invalid_client",
                "error_description": "Client authentication failed",
            }
        token: str = self.issue_token(form["client_id"])
        return 200, {"access_token": token, "token_type": "Bearer", "expires_in": 86399}

    def answer_accounts(self, authorization: str) -> TossAnswer:
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        if self.accounts_rate_limited and self.over_accounts_limit():
            return 429, toss_error("rate-limit-exceeded", "호출 한도를 넘었습니다.")
        if self.ip_refused_at == "accounts":
            return 403, toss_error("ip-not-allowed", "허용되지 않은 IP 주소입니다.")
        return 200, {"result": self.accounts}

    def answer_prices(self, query: str, authorization: str) -> TossAnswer:
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        self.price_callers.append(self.token_owners[authorization.removeprefix("Bearer ")])
        if self.price_failure is not None:
            return self.price_failure[0], toss_error(self.price_failure[1], "정해 둔 실패")
        if self.price_result is not None:
            return 200, {"result": self.price_result}
        symbol: str = parse_qs(query).get("symbols", [""])[0]
        item: dict[str, str] = {"symbol": symbol, "timestamp": FAKE_PRICE_AT}
        return 200, {"result": [{**item, "lastPrice": FAKE_PRICE, "currency": "KRW"}]}

    def answer_stocks(self, query: str, authorization: str) -> TossAnswer:
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        self.stocks_callers.append(self.token_owners[authorization.removeprefix("Bearer ")])
        if self.stocks_failure is not None:
            return self.stocks_failure[0], toss_error(self.stocks_failure[1], "정해 둔 실패")
        symbol: str = parse_qs(query).get("symbols", [""])[0]
        name: str | None = self.stock_names.get(symbol)
        found: dict[str, object] = {"symbol": symbol, "name": name, "securityType": "STOCK"}
        return 200, {"result": [] if name is None else [found]}

    def answer_candles(self, authorization: str) -> TossAnswer:
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        if self.candle_failure is not None:
            return self.candle_failure[0], toss_error(self.candle_failure[1], "정해 둔 실패")
        today: list[dict[str, str]] = [toss_candle(TODAY, TODAY_CLOSE, 500)]
        closed_count: int = self.candle_count - (1 if self.with_today_candle else 0)
        newest_first: list[dict[str, str]] = closed_fake_candles(closed_count)[::-1]
        candles: list[dict[str, str]] = (today if self.with_today_candle else []) + newest_first
        if self.candles_broken:
            candles = [{**candles[0], "closePrice": "-"}, *candles[1:]]
        return 200, {"result": {"candles": candles, "nextBefore": "2026-01-01T00:00:00.000+09:00"}}

    def answer_history(self, query: str, authorization: str) -> TossAnswer:
        """histories 의 일봉 한 쪽. before 의 날을 포함해 그 앞 count 개를 최신부터."""
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        params: dict[str, str] = {k: v[0] for k, v in parse_qs(query).items()}
        self.candle_queries.append(params)
        symbol: str = params.get("symbol", "")
        asked: int = sum(1 for q in self.candle_queries if q.get("symbol") == symbol)
        if asked > self.history_fail_after.get(symbol, asked):
            return 500, toss_error("internal-error", "정해 둔 실패")
        candles: list[dict[str, str]] | None = (self.histories or {}).get(symbol)
        if candles is None:
            return 404, toss_error("stock-not-found", "종목을 찾을 수 없습니다.")
        return 200, {"result": self.history_page(candles, params)}

    def history_page(
        self, candles: list[dict[str, str]], params: dict[str, str]
    ) -> dict[str, object]:
        before: str = params.get("before", "9999")[:10]
        upto: list[dict[str, str]] = [c for c in candles if c["timestamp"][:10] <= before]
        page: list[dict[str, str]] = upto[-int(params.get("count", "100")) :]
        rest: list[dict[str, str]] = upto[: len(upto) - len(page)]
        next_before: str | None = rest[-1]["timestamp"] if rest else None
        if self.overlapping_pages and rest:
            next_before = page[0]["timestamp"]
        return {"candles": page[::-1], "nextBefore": next_before}

    def answer_buying_power(self, authorization: str, account: str) -> TossAnswer:
        refused: TossAnswer | None = self.refuse_token(authorization)
        if refused is not None:
            return refused
        owner: str = self.token_owners[authorization.removeprefix("Bearer ")]
        self.buying_power_callers.append((owner, account))
        if self.buying_power_failure is not None:
            status, code = self.buying_power_failure
            return status, toss_error(code, "정해 둔 실패")
        return 200, {"result": {"currency": "KRW", "cashBuyingPower": self.buying_power}}

    def refuse_key(self) -> None:
        """어떤 키도 받지 않는다 (401 invalid_client)."""
        self.valid_keys = set()

    def stop_answering(self) -> None:
        """공인 IP 말고 모든 요청에 503 으로 답한다."""
        self.forced_status = 503

    def over_accounts_limit(self) -> bool:
        now: float = time.monotonic()
        over: bool = now - self.last_accounts_call < 1.0
        self.last_accounts_call = now
        return over

    def answer(
        self,
        method: str,
        target: str,
        form: dict[str, str],
        authorization: str,
        account: str = "",
    ) -> TossAnswer:
        """요청 하나에 대한 상태 코드와 응답 본문. 받은 경로를 paths 에 쌓는다."""
        path, query = urlsplit(target)[2:4]
        self.paths.append(path)
        self.queries[path] = query
        if path == "/api/v1/candles":
            self.candle_gate.wait(HOLD_SECONDS)
        if (method, path) == ("GET", PUBLIC_IP_PATH):
            return (500, {}) if self.public_ip is None else (200, {"text": self.public_ip})
        if self.forced_status is not None:
            return self.forced_status, toss_error("forced", "정해 둔 응답")
        return self.answer_toss(f"{method} {path}", query, form, authorization, account)

    def answer_toss(
        self, route: str, query: str, form: dict[str, str], authorization: str, account: str
    ) -> TossAnswer:
        """토스 경로 하나의 응답. 없는 경로는 404."""
        if route == "POST /oauth2/token":
            return self.answer_token(form)
        if route == "GET /api/v1/accounts":
            return self.answer_accounts(authorization)
        if route == "GET /api/v1/prices":
            return self.answer_prices(query, authorization)
        if route == "GET /api/v1/stocks":
            return self.answer_stocks(query, authorization)
        if route == "GET /api/v1/candles" and self.histories is not None:
            return self.answer_history(query, authorization)
        if route == "GET /api/v1/candles":
            return self.answer_candles(authorization)
        if route == "GET /api/v1/buying-power":
            return self.answer_buying_power(authorization, account)
        return 404, toss_error("not-found", "없는 경로")

    def reply(self, request: FakeRequest) -> FakeReply:
        """가짜 서버 뼈대가 부르는 응답 함수. {"text": ...} 는 평문으로 보낸다 (공인 IP 서비스)."""
        form: dict[str, str] = {k: v[0] for k, v in parse_qs(request.body.decode()).items()}
        authorization: str = request.headers.get("authorization", "")
        account: str = request.headers.get("x-tossinvest-account", "")
        status, body = self.answer(request.method, request.path, form, authorization, account)
        text: object = body.get("text")
        return text_reply(status, str(text)) if text is not None else json_reply(status, body)
