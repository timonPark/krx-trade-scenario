"""텔레그램 Bot API 로 메시지 하나를 보낸다.

봇 토큰은 요청 주소의 경로에 들어간다. 요청은 outbound.call 로 보내 주소가 로그, 오류 메시지,
traceback 에 나오지 않게 한다.
"""

import re
from typing import Literal

from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.secrets import TelegramDestination, load_telegram_destination
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.outbound import Unreachable, call

TEST_MESSAGE: str = "krx-trade-scenario 시험 메시지입니다"
# 텔레그램 봇 토큰의 모양. 다르면 주소의 경로를 바꿀 수 있으므로 부르지 않는다.
BOT_TOKEN_PATTERN: re.Pattern[str] = re.compile(r"\d+:[A-Za-z0-9_-]+")
FailureReason = Literal["invalid_token", "chat_not_found", "unreachable"]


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
        return call("POST", url, json={"chat_id": destination.chat_id, "text": text}).status_code
    except Unreachable:
        raise TelegramRefused("unreachable") from None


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
