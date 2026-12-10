"""연결 설정의 "이 PC 의 IP" 칸: 토스가 이 PC 의 IP 를 받는지 확인한다.

현재 비밀번호로 저장된 토스 키를 풀어 토스에 조회를 한 번 보내 보고, 결과를 저장한다.
확인하지 못했으면(토스에 닿지 못함, 키 거부) 전에 저장한 결과를 그대로 둔다.
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.ip_status import IpCheckRecord, save_ip_check
from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.toss_key import (
    TossKeyMissing,
    UnlockedToss,
    WrongPassword,
    unlock_toss_key,
)
from krx_trade_scenario.api.auth import Locked, Refusal, Refused, require_account
from krx_trade_scenario.broker.toss import (
    IpCheckResult,
    TossKeyRejected,
    TossUnreachable,
    check_ip_allowed,
)
from krx_trade_scenario.db import get_db

router: APIRouter = APIRouter(prefix="/api/connection")


class IpCheckRequest(BaseModel):
    password: str


class IpCheckAnswer(BaseModel):
    """방금 한 확인의 결과. 공인 IP 를 알아내지 못했으면 address 만 null 이다."""

    address: str | None
    allowed: bool
    checked_at: datetime


def unlock_or_refuse(account: Account, password: str) -> UnlockedToss:
    """틀린 비밀번호는 403, 넣은 키가 없으면 409 로 거절한다. 잠긴 계정은 앱이 423 으로 바꾼다."""
    try:
        return unlock_toss_key(account, password)
    except WrongPassword:
        raise Refused(403, "wrong_password") from None
    except TossKeyMissing:
        raise Refused(409, "no_toss_key") from None


def check_ip_or_refuse(unlocked: UnlockedToss) -> IpCheckResult:
    """토스에 IP 를 확인한다. 키가 거부되면 422, 닿지 못하면 502 로 거절한다."""
    try:
        return check_ip_allowed(unlocked.key)
    except TossKeyRejected:
        raise Refused(422, "invalid_key") from None
    except TossUnreachable:
        raise Refused(502, "unreachable") from None


@router.post(
    "/ip-check",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        409: {"model": Refusal},
        422: {"model": Refusal},
        423: {"model": Locked},
        502: {"model": Refusal},
    },
)
def check_ip(
    body: IpCheckRequest,
    account: Annotated[Account, Depends(require_account)],
    db: Annotated[Session, Depends(get_db)],
) -> IpCheckAnswer:
    result: IpCheckResult = check_ip_or_refuse(unlock_or_refuse(account, body.password))
    checked_at: datetime = datetime.now(UTC)
    save_ip_check(db, account.id, IpCheckRecord(result.address, result.allowed, checked_at))
    return IpCheckAnswer(address=result.address, allowed=result.allowed, checked_at=checked_at)
