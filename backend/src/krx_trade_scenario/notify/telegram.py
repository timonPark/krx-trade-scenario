"""텔레그램 Bot API 로 메시지 하나를 보낸다.

봇 토큰은 요청 주소의 경로에 들어간다. 주소를 찍는 httpx 의 요청 로그를 막고, 실패를 알릴 때도
원래 예외를 잇지 않아 주소가 오류 메시지나 traceback 에 나오지 않게 한다.
"""

import logging
import re
from typing import Literal

import httpx
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.secrets import TelegramDestination, load_telegram_destination
from krx_trade_scenario.config import get_settings

TEST_MESSAGE: str = "krx-trade-scenario 시험 메시지입니다"
SEND_TIMEOUT_SECONDS: float = 10.0
# 텔레그램 봇 토큰의 모양. 다르면 주소의 경로를 바꿀 수 있으므로 부르지 않는다.
BOT_TOKEN_PATTERN: re.Pattern[str] = re.compile(r"\d+:[A-Za-z0-9_-]+")
FailureReason = Literal["invalid_token", "chat_not_found", "unreachable"]

_REQUEST_LOGGERS: tuple[str, ...] = ("httpx", "httpcore")
_logger_name: str
for _logger_name in _REQUEST_LOGGERS:
    logging.getLogger(_logger_name).setLevel(logging.WARNING)


class TelegramRefused(Exception):
    """텔레그램이 메시지를 받지 않았거나 닿지 못했다. reason 으로 이유를 가린다."""

    def __init__(self, reason: FailureReason) -> None:
        super().__init__(reason)
        self.reason: FailureReason = reason


class TelegramMissing(Exception):
    """계정이 텔레그램 정보를 넣지 않았다."""


def reason_for_status(status_code: int) -> FailureReason | None:
    """텔레그램 응답의 상태 코드를 실패 이유로 읽는다. 성공이면 None."""
    if 200 <= status_code < 300:
        return None
    if status_code in (401, 404):
        return "invalid_token"
    if status_code in (400, 403):
        return "chat_not_found"
    return "unreachable"


def post_send_message(destination: TelegramDestination, text: str) -> int:
    """sendMessage 를 부르고 상태 코드를 돌려준다. 닿지 못하면 TelegramRefused("unreachable")."""
    url: str = f"{get_settings().telegram_base_url}/bot{destination.bot_token}/sendMessage"
    try:
        response: httpx.Response = httpx.post(
            url, json={"chat_id": destination.chat_id, "text": text}, timeout=SEND_TIMEOUT_SECONDS
        )
    except httpx.HTTPError:
        raise TelegramRefused("unreachable") from None
    return response.status_code


def send_telegram_message(destination: TelegramDestination, text: str) -> None:
    """메시지 하나를 보낸다. 받지 않았으면 TelegramRefused."""
    if not BOT_TOKEN_PATTERN.fullmatch(destination.bot_token):
        raise TelegramRefused("invalid_token")
    reason: FailureReason | None = reason_for_status(post_send_message(destination, text))
    if reason is not None:
        raise TelegramRefused(reason)


def send_telegram_to_account(db: Session, account_id: int, text: str) -> None:
    """계정이 저장한 곳으로 메시지 하나를 보낸다. 저장한 적이 없으면 TelegramMissing."""
    destination: TelegramDestination | None = load_telegram_destination(db, account_id)
    if destination is None:
        raise TelegramMissing()
    send_telegram_message(destination, text)
