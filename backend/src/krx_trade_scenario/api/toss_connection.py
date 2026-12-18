"""연결 설정의 토스증권 칸: 계좌 목록 받아 보기와 토스 키 저장.

두 경로 모두 현재 비밀번호를 먼저 확인하고, 맞을 때만 토스를 부른다. 토스 키와 가리지 않은
계좌번호는 어떤 응답에도 담지 않는다. 실패하면 저장하지 않아 전에 저장한 값이 그대로 남는다.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.service import Account, verify_account_password
from krx_trade_scenario.accounts.session_toss import replace_account_toss
from krx_trade_scenario.accounts.sessions import keep_session_toss
from krx_trade_scenario.accounts.toss_key import (
    ChosenAccount,
    TossKey,
    UnlockedToss,
    WrongPassword,
    save_toss_connection,
    seal_toss_key,
)
from krx_trade_scenario.api.auth import (
    Locked,
    Refusal,
    Refused,
    SessionCookie,
    require_account,
)
from krx_trade_scenario.api.connection import FilledText, TossStatus
from krx_trade_scenario.broker.toss import (
    TossAccount,
    list_toss_accounts,
    mask_account_no,
)
from krx_trade_scenario.db import get_db

router: APIRouter = APIRouter(prefix="/api/connection/toss")
REFUSALS: dict[int | str, dict[str, object]] = {
    401: {"model": Refusal},
    403: {"model": Refusal},
    422: {"model": Refusal},
    423: {"model": Locked},
    502: {"model": Refusal},
}


class TossKeyInput(BaseModel):
    """토스 키와, 그 키를 암호화할 현재 비밀번호."""

    client_id: FilledText
    client_secret: FilledText
    password: str


class TossKeyChoice(TossKeyInput):
    account_ref: FilledText


class TossAccountOption(BaseModel):
    """고를 수 있는 계좌. account_ref 로 그 계좌를 다시 가리킨다."""

    account_ref: str
    brokerage_account: str
    kind: str


class TossAccountOptions(BaseModel):
    accounts: list[TossAccountOption]


def to_option(account: TossAccount) -> TossAccountOption:
    return TossAccountOption(
        account_ref=str(account.account_seq),
        brokerage_account=mask_account_no(account.account_no),
        kind=account.kind,
    )


def require_password(account: Account, password: str) -> None:
    """현재 비밀번호가 틀리면 WrongPassword (앱이 403 으로 바꾼다). 틀린 시도는 잠금 횟수에 센다."""
    if not verify_account_password(account, password):
        raise WrongPassword()


def fetch_toss_accounts(body: TossKeyInput) -> list[TossAccount]:
    """토스에서 계좌 목록을 받는다.

    실패하면 ServiceRefused (앱이 422, 닿지 못하면 502 로 바꾼다).
    """
    return list_toss_accounts(TossKey(client_id=body.client_id, client_secret=body.client_secret))


def find_chosen(accounts: list[TossAccount], account_ref: str) -> ChosenAccount:
    account: TossAccount
    for account in accounts:
        if str(account.account_seq) == account_ref:
            return ChosenAccount(account.account_seq, mask_account_no(account.account_no))
    raise Refused(422, "unknown_account")


@router.post("/accounts", responses=REFUSALS)
def read_toss_accounts(
    body: TossKeyInput, account: Annotated[Account, Depends(require_account)]
) -> TossAccountOptions:
    """그 키로 고를 수 있는 계좌를 보여 준다. 아무것도 저장하지 않는다."""
    require_password(account, body.password)
    return TossAccountOptions(accounts=[to_option(a) for a in fetch_toss_accounts(body)])


@router.put("", responses=REFUSALS)
def save_toss(
    body: TossKeyChoice,
    account: Annotated[Account, Depends(require_account)],
    db: Annotated[Session, Depends(get_db)],
    krx_session: SessionCookie = None,
) -> TossStatus:
    """고른 계좌가 토스의 목록에 있으면 키를 암호화해 저장하고, 세션들의 메모리 키도 바꾼다."""
    require_password(account, body.password)
    chosen: ChosenAccount = find_chosen(fetch_toss_accounts(body), body.account_ref)
    key: TossKey = TossKey(client_id=body.client_id, client_secret=body.client_secret)
    save_toss_connection(db, account.id, seal_toss_key(key, body.password, account.id), chosen)
    unlocked: UnlockedToss = UnlockedToss(key=key, account_seq=chosen.account_seq)
    replace_account_toss(account.id, unlocked)
    keep_session_toss(db, str(krx_session), account.id, unlocked)
    return TossStatus(connected=True, brokerage_account=chosen.brokerage_account)
