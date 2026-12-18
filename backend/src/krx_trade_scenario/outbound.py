"""바깥 서비스(토스, 텔레그램, 공인 IP 서비스 등)로 요청 하나를 보낸다.

요청 주소나 본문에 비밀(봇 토큰, 토스 키)이 들 수 있다. 그래서 httpx 의 요청 로그를 막고,
닿지 못했을 때 원래 예외를 잇지 않은 Unreachable 을 던져 주소가 오류 메시지나 traceback 에
나오지 않게 한다.

과거 자료 모으기처럼 같은 서비스를 많이 부를 때는 keep_gap 으로 주소마다 호출 사이의 최소 간격을
정한다. 정하지 않은 주소(웹 서버가 부르는 것)는 기다리지 않는다.
"""

import logging
import threading
import time
from typing import Literal
from urllib.parse import SplitResult, urlsplit

import httpx

TIMEOUT_SECONDS: float = 10.0
Service = Literal["toss", "dart", "naver", "telegram"]
_REQUEST_LOGGERS: tuple[str, ...] = ("httpx", "httpcore")
for _logger_name in _REQUEST_LOGGERS:
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


# 주소(scheme://host:port) → 최소 간격(초), 마지막으로 보낸 때(time.monotonic).
_gaps: dict[str, float] = {}
_last_sent: dict[str, float] = {}
_gap_lock: threading.Lock = threading.Lock()


def origin_of(url: str) -> str:
    parts: SplitResult = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def keep_gap(base_url: str, seconds: float) -> None:
    """그 주소로 보내는 호출 사이를 seconds 초 이상 띄운다."""
    with _gap_lock:
        _gaps[origin_of(base_url)] = seconds


def forget_gaps() -> None:
    """정한 간격을 모두 지운다. 테스트가 쓴다."""
    with _gap_lock:
        _gaps.clear()
        _last_sent.clear()


def reserve_send_time(origin: str) -> float | None:
    """그 주소에 간격이 정해져 있으면 다음에 보내도 되는 때를 잡아 돌려준다. 없으면 None."""
    with _gap_lock:
        gap: float | None = _gaps.get(origin)
        if gap is None:
            return None
        at: float = max(_last_sent.get(origin, float("-inf")) + gap, time.monotonic())
        _last_sent[origin] = at
        return at


def wait_for_gap(url: str) -> None:
    """그 주소에 간격이 정해져 있으면, 앞 호출에서 간격이 지날 때까지 기다린다.

    기다리는 동안 잠금을 쥐지 않아 다른 주소의 호출은 막지 않는다.
    """
    at: float | None = reserve_send_time(origin_of(url))
    wait: float = 0.0 if at is None else at - time.monotonic()
    if wait > 0:
        time.sleep(wait)


class Unreachable(Exception):
    """바깥 서비스에 닿지 못했다. 원래 예외(주소가 든)를 담지 않는다."""


class ServiceRefused(Exception):
    """바깥 서비스가 요청을 받지 않았거나 닿지 못했다. service 와 reason 으로 가린다.

    reason 은 서비스 모듈의 실패 이유(broker/toss.py, notify/telegram.py, collect/dart.py,
    collect/naver.py)다. 주소와 비밀은 담지 않는다.
    """

    def __init__(self, service: Service, reason: str) -> None:
        super().__init__(reason)
        self.service: Service = service
        self.reason: str = reason


def call(
    method: str,
    url: str,
    *,
    json: object | None = None,
    form: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """요청 하나를 보내고 응답을 돌려준다. 상태 코드는 보지 않는다. 닿지 못하면 Unreachable."""
    wait_for_gap(url)
    try:
        return httpx.request(
            method, url, json=json, data=form, headers=headers, timeout=TIMEOUT_SECONDS
        )
    except (httpx.HTTPError, httpx.InvalidURL):
        # InvalidURL 은 HTTPError 가 아니다. 메시지에 주소가 들어 있어 함께 막는다.
        pass
    # except 블록 밖에서 던져야 __context__ 에도 원래 예외가 남지 않는다.
    raise Unreachable()
