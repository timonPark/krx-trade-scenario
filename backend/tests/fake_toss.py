"""테스트 안에서 띄우는 가짜 토스증권 Open API 서버. 토큰 발급과 계좌 목록만 흉내 낸다.

요청·응답의 모양은 docs/toss-api.md 를 따른다. 틀린 키에는 401 invalid_client 를 돌려주고,
ip_refused_at 으로 토큰 발급이나 계좌 목록에서의 IP 거부를, accounts 를 비우면 계좌가 없는 경우를
만든다. 받은 요청의 경로를 모은다.
"""

import json
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

FAKE_CLIENT_ID: str = "tsck_live_fake-client-id-for-tests"
FAKE_CLIENT_SECRET: str = "fake-client-secret-for-tests-0123"
FAKE_ACCESS_TOKEN: str = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJmYWtlIn0.ZmFrZS1zaWduYXR1cmU"
# 같은 가짜 서버가 공인 IP 를 알려 주는 바깥 서비스(GET /ip, 평문 본문)도 흉내 낸다.
FAKE_PUBLIC_IP: str = "203.0.113.7"
FIRST_ACCOUNT_NO: str = "12345678901"
SECOND_ACCOUNT_NO: str = "98765432109"
Answer = tuple[int, dict[str, object]]


def toss_account(account_no: str, seq: int, kind: str = "BROKERAGE") -> dict[str, object]:
    return {"accountNo": account_no, "accountSeq": seq, "accountType": kind}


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
    paths: list[str] = field(default_factory=list)
    base_url: str = ""

    def answer_token(self, form: dict[str, str]) -> Answer:
        if self.ip_refused_at == "token":
            return 403, {"error": "access_denied", "error_description": "IP not allowed"}
        if (form.get("client_id", ""), form.get("client_secret", "")) not in self.valid_keys:
            return 401, {
                "error": "invalid_client",
                "error_description": "Client authentication failed",
            }
        return 200, {"access_token": FAKE_ACCESS_TOKEN, "token_type": "Bearer", "expires_in": 86399}

    def answer_accounts(self, authorization: str) -> Answer:
        if authorization != f"Bearer {FAKE_ACCESS_TOKEN}":
            return 401, toss_error("invalid-token", "유효하지 않은 토큰입니다.")
        if self.accounts_rate_limited and self.over_accounts_limit():
            return 429, toss_error("rate-limit-exceeded", "호출 한도를 넘었습니다.")
        if self.ip_refused_at == "accounts":
            return 403, toss_error("ip-not-allowed", "허용되지 않은 IP 주소입니다.")
        return 200, {"result": self.accounts}

    def over_accounts_limit(self) -> bool:
        now: float = time.monotonic()
        over: bool = now - self.last_accounts_call < 1.0
        self.last_accounts_call = now
        return over

    def answer(self, method: str, path: str, form: dict[str, str], authorization: str) -> Answer:
        """요청 하나에 대한 상태 코드와 응답 본문. 받은 경로를 paths 에 쌓는다."""
        self.paths.append(path)
        if (method, path) == ("GET", "/ip"):
            return (500, {}) if self.public_ip is None else (200, {"text": self.public_ip})
        if self.forced_status is not None:
            return self.forced_status, toss_error("forced", "정해 둔 응답")
        if (method, path) == ("POST", "/oauth2/token"):
            return self.answer_token(form)
        if (method, path) == ("GET", "/api/v1/accounts"):
            return self.answer_accounts(authorization)
        return 404, toss_error("not-found", "없는 경로")


def read_form(handler: BaseHTTPRequestHandler) -> dict[str, str]:
    length: int = int(handler.headers.get("Content-Length", "0"))
    parsed: dict[str, list[str]] = parse_qs(handler.rfile.read(length).decode())
    return {name: values[0] for name, values in parsed.items()}


def make_handler(fake: FakeToss) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.reply(*fake.answer("POST", self.path, read_form(self), ""))

        def do_GET(self) -> None:
            self.reply(*fake.answer("GET", self.path, {}, self.headers.get("Authorization", "")))

        def reply(self, status: int, body: dict[str, object]) -> None:
            # {"text": ...} 는 평문으로 보낸다 (공인 IP 서비스의 응답 모양).
            text: object = body.get("text")
            payload: bytes = str(text).encode() if text is not None else json.dumps(body).encode()
            self.send_response(status)
            self.send_header(
                "Content-Type", "text/plain" if text is not None else "application/json"
            )
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            """요청마다 표준 오류에 찍지 않는다."""

    return Handler


def start_fake_toss() -> tuple[FakeToss, ThreadingHTTPServer]:
    fake: FakeToss = FakeToss()
    server: ThreadingHTTPServer = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(fake))
    fake.base_url = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return fake, server
