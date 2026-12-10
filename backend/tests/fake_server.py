"""테스트 안에서 띄우는 가짜 바깥 서버의 뼈대.

가짜 서비스(텔레그램, 토스 등)는 요청 하나를 받아 답 하나를 돌려주는 함수만 가진다. 서버를 띄우고
끄는 일, 요청을 읽고 답을 쓰는 일은 여기서 한다.
"""

import json
import socket
import threading
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


@dataclass(frozen=True)
class FakeRequest:
    """받은 요청. 머리말 이름은 HTTP 처럼 대소문자를 가리지 않도록 소문자로 둔다."""

    method: str
    path: str
    headers: dict[str, str]
    body: bytes


@dataclass(frozen=True)
class FakeReply:
    status: int
    body: bytes
    content_type: str


AnswerFunction = Callable[[FakeRequest], FakeReply]


def json_reply(status: int, body: dict[str, object]) -> FakeReply:
    return FakeReply(status, json.dumps(body).encode(), "application/json")


def text_reply(status: int, text: str) -> FakeReply:
    return FakeReply(status, text.encode(), "text/plain")


@dataclass
class FakeServer:
    base_url: str
    server: ThreadingHTTPServer

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def read_request(handler: BaseHTTPRequestHandler) -> FakeRequest:
    length: int = int(handler.headers.get("Content-Length", "0"))
    headers: dict[str, str] = {name.lower(): value for name, value in handler.headers.items()}
    return FakeRequest(handler.command, handler.path, headers, handler.rfile.read(length))


def make_handler(answer: AnswerFunction) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.write_reply(answer(read_request(self)))

        def do_POST(self) -> None:
            self.write_reply(answer(read_request(self)))

        def write_reply(self, reply: FakeReply) -> None:
            self.send_response(reply.status)
            self.send_header("Content-Type", reply.content_type)
            self.send_header("Content-Length", str(len(reply.body)))
            self.end_headers()
            self.wfile.write(reply.body)

        def log_message(self, format: str, *args: object) -> None:
            """요청마다 표준 오류에 찍지 않는다."""

    return Handler


def start_fake_server(answer: AnswerFunction) -> FakeServer:
    """127.0.0.1 의 빈 포트에 띄운다. 다 쓰면 close() 로 끈다."""
    server: ThreadingHTTPServer = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(answer))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return FakeServer(f"http://127.0.0.1:{server.server_address[1]}", server)


def closed_port_url() -> str:
    """아무도 듣지 않는 주소. 바깥 서비스에 닿지 못하는 경우를 만든다."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"
