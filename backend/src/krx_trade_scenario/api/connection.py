"""연결 설정: 계정의 토스·텔레그램·IP 상태와 텔레그램 저장.

토스 키 저장은 toss_connection.py, IP 확인은 ip_check.py 에 있다.

저장한 비밀 정보는 어떤 응답에도 담지 않는다. 연결됐는지만 알린다.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, StringConstraints
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.ip_status import IpCheckRecord, find_ip_check
from krx_trade_scenario.accounts.secrets import (
    TelegramDestination,
    has_telegram_destination,
    save_telegram_destination,
)
from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.toss_key import find_brokerage_account
from krx_trade_scenario.api.auth import Refusal, Refused, require_account
from krx_trade_scenario.db import get_db
from krx_trade_scenario.notify.telegram import TEST_MESSAGE, TelegramRefused, send_telegram_message

router: APIRouter = APIRouter(prefix="/api/connection")
FilledText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class TossStatus(BaseModel):
    connected: bool
    brokerage_account: str | None


class TelegramStatus(BaseModel):
    connected: bool


class IpStatus(BaseModel):
    address: str | None
    allowed: bool | None
    checked_at: datetime | None


class Connection(BaseModel):
    """연결 설정 화면이 보여 주는 세 가지 상태."""

    toss: TossStatus
    telegram: TelegramStatus
    ip: IpStatus


class TelegramSetting(BaseModel):
    bot_token: FilledText
    chat_id: FilledText


@router.get("", responses={401: {"model": Refusal}, 403: {"model": Refusal}})
def read_connection(
    account: Annotated[Account, Depends(require_account)], db: Annotated[Session, Depends(get_db)]
) -> Connection:
    brokerage_account: str | None = find_brokerage_account(db, account.id)
    ip: IpCheckRecord = find_ip_check(db, account.id)
    return Connection(
        toss=TossStatus(
            connected=brokerage_account is not None, brokerage_account=brokerage_account
        ),
        telegram=TelegramStatus(connected=has_telegram_destination(db, account.id)),
        ip=IpStatus(address=ip.address, allowed=ip.allowed, checked_at=ip.checked_at),
    )


def send_test_message(destination: TelegramDestination) -> None:
    """시험 메시지를 보낸다. 실패하면 이유를 담은 422(닿지 못하면 502)로 거절한다."""
    try:
        send_telegram_message(destination, TEST_MESSAGE)
    except TelegramRefused as error:
        raise Refused(502 if error.reason == "unreachable" else 422, error.reason) from None


@router.put(
    "/telegram",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        422: {"model": Refusal},
        502: {"model": Refusal},
    },
)
def save_telegram(
    body: TelegramSetting,
    account: Annotated[Account, Depends(require_account)],
    db: Annotated[Session, Depends(get_db)],
) -> TelegramStatus:
    """시험 메시지가 전송되면 저장한다. 실패하면 전에 저장한 값을 그대로 둔다."""
    destination: TelegramDestination = TelegramDestination(
        bot_token=body.bot_token, chat_id=body.chat_id
    )
    send_test_message(destination)
    save_telegram_destination(db, account.id, destination)
    return TelegramStatus(connected=True)
