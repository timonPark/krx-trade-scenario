"""매수 가능 금액: 현재 비밀번호를 다시 받아, 그 계정이 고른 계좌의 금액을 토스에서 읽는다.

내 돈은 로그인 비밀번호를 다시 넣어야 본다 (#66). 비밀번호가 맞을 때만 토스를 부르고, 받은 금액은
저장하지 않는다. 토스 키는 로그인 동안 풀어 둔 것을 쓰고, 메모리에 없으면(서버를 다시 켬) 이
비밀번호로 푼다.
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.session_toss import find_session_toss
from krx_trade_scenario.accounts.sessions import session_key
from krx_trade_scenario.accounts.toss_key import TossKeyMissing, UnlockedToss, open_saved_toss
from krx_trade_scenario.api.auth import Locked, Refusal, SessionCookie, require_account
from krx_trade_scenario.api.toss_connection import require_password
from krx_trade_scenario.broker.toss import fetch_buying_power
from krx_trade_scenario.db import get_db

router: APIRouter = APIRouter(prefix="/api/account")


class BuyingPowerRequest(BaseModel):
    """금액을 볼 때마다 다시 넣는 현재 비밀번호."""

    password: str


class BuyingPower(BaseModel):
    """현금 매수 가능 금액(원)과 토스에서 읽은 시각."""

    amount: int
    checked_at: datetime


def find_or_unlock_toss(db: Session, account: Account, session: str, password: str) -> UnlockedToss:
    """세션에 풀어 둔 키, 없으면 이미 확인한 비밀번호로 저장된 키를 푼다.

    넣은 키가 없으면 TossKeyMissing (409 no_toss_key).
    """
    held: UnlockedToss | None = find_session_toss(session_key(session), account.id)
    unlocked: UnlockedToss | None = held or open_saved_toss(db, account.id, password)
    if unlocked is None:
        raise TossKeyMissing()
    return unlocked


@router.post(
    "/buying-power",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        409: {"model": Refusal},
        422: {"model": Refusal},
        423: {"model": Locked},
        502: {"model": Refusal},
    },
)
def read_buying_power(
    body: BuyingPowerRequest,
    account: Annotated[Account, Depends(require_account)],
    db: Annotated[Session, Depends(get_db)],
    krx_session: SessionCookie = None,
) -> BuyingPower:
    """틀린 비밀번호는 403 (잠금 횟수에 센다), 잠김 423, 키 없음 409, 토스 실패는 422·502."""
    require_password(account, body.password)
    toss: UnlockedToss = find_or_unlock_toss(db, account, str(krx_session), body.password)
    amount: int = fetch_buying_power(toss.key, toss.account_seq)
    return BuyingPower(amount=amount, checked_at=datetime.now(UTC))
