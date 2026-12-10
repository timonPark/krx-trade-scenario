"""테스트 안에서 띄우는 가짜 텔레그램 Bot API 서버. sendMessage 만 흉내 낸다.

실제 텔레그램처럼 틀린 토큰에는 401, 없는 대화방에는 400 을 돌려주고, 받은 메시지를 모은다.
"""

import json
import socket
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FAKE_BOT_TOKEN: str = "123456:fake-bot-token_for-tests"
FAKE_CHAT_ID: str = "987654321"
ANOTHER_BOT_TOKEN: str = "654321:another-fake-bot-token"
ANOTHER_CHAT_ID: str = "111222333"


@dataclass
class ReceivedMessage:
    bot_token: str
    chat_id: str
    text: str


@dataclass
class FakeTelegram:
    """받아 주는 토큰과 대화방을 정해 두고, 받은 메시지를 received 에 쌓는다."""

    valid_tokens: set[str] = field(default_factory=lambda: {FAKE_BOT_TOKEN, ANOTHER_BOT_TOKEN})
    valid_chat_ids: set[str] = field(default_factory=lambda: {FAKE_CHAT_ID, ANOTHER_CHAT_ID})
    received: list[ReceivedMessage] = field(default_factory=list)
    base_url: str = ""
    # 정해 두면 모든 요청에 이 상태 코드로 답한다 (404, 403, 429, 500 같은 드문 응답을 만든다).
    forced_status: int | None = None

    def answer(self, path: str, body: dict[str, object]) -> tuple[int, dict[str, object]]:
        """요청 경로와 본문에 대한 상태 코드와 응답 본문."""
        if self.forced_status is not None:
            return self.forced_status, {"ok": False, "error_code": self.forced_status}
        token: str = path.removeprefix("/bot").removesuffix("/sendMessage")
        if token not in self.valid_tokens:
            return 401, {"ok": False, "error_code": 401, "description": "Unauthorized"}
        chat_id: str = str(body.get("chat_id"))
        if chat_id not in self.valid_chat_ids:
            return 400, {
                "ok": False,
                "error_code": 400,
                "description": "Bad Request: chat not found",
            }
        self.received.append(ReceivedMessage(token, chat_id, str(body.get("text"))))
        return 200, {"ok": True, "result": {"message_id": len(self.received)}}


def make_handler(fake: FakeTelegram) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length: int = int(self.headers.get("Content-Length", "0"))
            body: dict[str, object] = json.loads(self.rfile.read(length) or b"{}")
            status, answer = fake.answer(self.path, body)
            payload: bytes = json.dumps(answer).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            """요청마다 표준 오류에 찍지 않는다."""

    return Handler


def start_fake_telegram() -> tuple[FakeTelegram, ThreadingHTTPServer]:
    fake: FakeTelegram = FakeTelegram()
    server: ThreadingHTTPServer = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(fake))
    fake.base_url = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return fake, server


def closed_port_url() -> str:
    """아무도 듣지 않는 주소. 텔레그램에 닿지 못하는 경우를 만든다."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"
