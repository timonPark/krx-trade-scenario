"""로그인, 로그아웃, 내 계정. 로그인이 필요한 경로는 require_account 를 쓴다."""

from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.service import Account, Role, authenticate
from krx_trade_scenario.accounts.session_toss import (
    TossKeyLocked,
    find_session_toss,
    forget_expired_session_toss,
    forget_session_toss,
)
from krx_trade_scenario.accounts.sessions import (
    SESSION_LIFETIME,
    end_session,
    find_session_account,
    keep_session_toss,
    session_key,
    start_session,
)
from krx_trade_scenario.accounts.toss_key import (
    TossKeyMissing,
    UnlockedToss,
    find_brokerage_account,
    open_saved_toss,
)
from krx_trade_scenario.broker.toss import FailureReason as TossFailure
from krx_trade_scenario.collect.dart import DartFailure
from krx_trade_scenario.collect.naver import NaverFailure
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.db import get_db
from krx_trade_scenario.notify.telegram import FailureReason as TelegramFailure

SESSION_COOKIE: str = "krx_session"
router: APIRouter = APIRouter(prefix="/api/auth")
# 로그인하지 않고 부를 수 있는 경로. 그 밖의 /api 경로는 모두 require_account 를 거쳐야 한다.
PUBLIC_API_PATHS: frozenset[str] = frozenset({"/api/health", "/api/auth/login", "/api/auth/logout"})
# 거절 본문의 이유. 이 앱이 정한 것과 바깥 서비스의 거절(ServiceRefused) 이유다.
RefusalReason = (
    Literal[
        "not_logged_in",
        "suspended",
        "wrong_credentials",
        "unknown_account",
        "wrong_password",
        "no_toss_key",
        "toss_key_locked",
        "unreachable",
        "invalid_request",
    ]
    | TossFailure
    | TelegramFailure
    | DartFailure
    | NaverFailure
)


class LoginRequest(BaseModel):
    login_id: str
    password: str


class LoggedInAccount(BaseModel):
    id: int
    login_id: str
    role: Role


class Refusal(BaseModel):
    """실패한 요청의 본문. reason 으로 화면이 안내 문구를 고른다."""

    reason: RefusalReason


class Locked(BaseModel):
    """잠긴 계정의 423 본문. reason 은 늘 "locked" 다."""

    reason: Literal["locked"]
    retry_after_seconds: int


class Refused(Exception):
    """요청을 거절한다. 앱이 `{ reason }` 본문과 상태 코드로 바꿔 돌려준다."""

    def __init__(self, status_code: int, reason: RefusalReason) -> None:
        super().__init__(reason)
        self.status_code: int = status_code
        self.reason: RefusalReason = reason


SessionCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def require_account(
    db: Annotated[Session, Depends(get_db)], krx_session: SessionCookie = None
) -> Account:
    """로그인한 계정. 로그인하지 않았으면 401, 정지된 계정이면 403. 끝난 세션의 토스 키를 치운다."""
    forget_expired_session_toss()
    account: Account | None = find_session_account(db, krx_session) if krx_session else None
    if account is None:
        raise Refused(401, "not_logged_in")
    if account.suspended:
        forget_session_toss(session_key(str(krx_session)))
        raise Refused(403, "suspended")
    return account


def require_session_toss(
    account: Annotated[Account, Depends(require_account)],
    db: Annotated[Session, Depends(get_db)],
    krx_session: SessionCookie = None,
) -> UnlockedToss:
    """로그인할 때 풀어 둔 토스 키와 고른 계좌. 비밀번호를 묻지 않는 조회가 쓴다.

    키를 넣지 않은 계정이면 TossKeyMissing (409 no_toss_key), 키는 있으나 이 세션의 메모리에
    없으면(서버를 다시 켬) TossKeyLocked (409 toss_key_locked).
    """
    unlocked: UnlockedToss | None = find_session_toss(session_key(str(krx_session)), account.id)
    if unlocked is not None:
        return unlocked
    if find_brokerage_account(db, account.id) is None:
        raise TossKeyMissing()
    raise TossKeyLocked()


def to_logged_in(account: Account) -> LoggedInAccount:
    return LoggedInAccount(id=account.id, login_id=account.login_id, role=account.role)


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=get_settings().tls_enabled,
        path="/",
    )


@router.post(
    "/login",
    responses={
        401: {"model": Refusal},
        403: {"model": Refusal},
        422: {"model": Refusal},
        423: {"model": Locked},
    },
)
def login(
    body: LoginRequest, response: Response, db: Annotated[Session, Depends(get_db)]
) -> LoggedInAccount:
    account: Account | None = authenticate(db, body.login_id, body.password)
    if account is None:
        raise Refused(401, "wrong_credentials")
    if account.suspended:
        raise Refused(403, "suspended")
    # 세션보다 먼저 푼다. 풀다 실패하면 세션 행이 남지 않는다.
    unlocked: UnlockedToss | None = open_saved_toss(db, account.id, body.password)
    token: str = start_session(db, account)
    if unlocked is not None:
        keep_session_toss(db, token, account.id, unlocked)
    set_session_cookie(response, token)
    return to_logged_in(account)


@router.post("/logout", status_code=204)
def logout(db: Annotated[Session, Depends(get_db)], krx_session: SessionCookie = None) -> Response:
    if krx_session:
        end_session(db, krx_session)
    response: Response = Response(status_code=204)
    response.delete_cookie(
        SESSION_COOKIE,
        path="/",
        httponly=True,
        samesite="strict",
        secure=get_settings().tls_enabled,
    )
    return response


@router.get("/me", responses={401: {"model": Refusal}, 403: {"model": Refusal}})
def me(account: Annotated[Account, Depends(require_account)]) -> LoggedInAccount:
    return to_logged_in(account)
