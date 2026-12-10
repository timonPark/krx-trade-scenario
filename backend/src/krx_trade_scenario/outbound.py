"""바깥 서비스(토스, 텔레그램, 공인 IP 서비스 등)로 요청 하나를 보낸다.

요청 주소나 본문에 비밀(봇 토큰, 토스 키)이 들 수 있다. 그래서 httpx 의 요청 로그를 막고,
닿지 못했을 때 원래 예외를 잇지 않은 Unreachable 을 던져 주소가 오류 메시지나 traceback 에
나오지 않게 한다.
"""

import logging

import httpx

TIMEOUT_SECONDS: float = 10.0
_REQUEST_LOGGERS: tuple[str, ...] = ("httpx", "httpcore")
for _logger_name in _REQUEST_LOGGERS:
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


class Unreachable(Exception):
    """바깥 서비스에 닿지 못했다. 원래 예외(주소가 든)를 담지 않는다."""


def call(
    method: str,
    url: str,
    *,
    json: object | None = None,
    form: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> httpx.Response:
    """요청 하나를 보내고 응답을 돌려준다. 상태 코드는 보지 않는다. 닿지 못하면 Unreachable."""
    try:
        return httpx.request(
            method, url, json=json, data=form, headers=headers, timeout=TIMEOUT_SECONDS
        )
    except (httpx.HTTPError, httpx.InvalidURL):
        # InvalidURL 은 HTTPError 가 아니다. 메시지에 주소가 들어 있어 함께 막는다.
        pass
    # except 블록 밖에서 던져야 __context__ 에도 원래 예외가 남지 않는다.
    raise Unreachable()
