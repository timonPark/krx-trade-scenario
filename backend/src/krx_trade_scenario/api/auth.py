"""로그인, 로그아웃, 내 계정. 로그인이 필요한 경로는 require_account 를 쓴다."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.service import Account, Role, authenticate
from krx_trade_scenario.accounts.sessions import (
    SESSION_LIFETIME,
    end_session,
    find_session_account,
    start_session,
)
from krx_trade_scenario.config import get_settings
from krx_trade_scenario.db import get_db

SESSION_COOKIE: str = "krx_session"
router: APIRouter = APIRouter(prefix="/api/auth")
# 로그인하지 않고 부를 수 있는 경로. 그 밖의 /api 경로는 모두 require_account 를 거쳐야 한다.
PUBLIC_API_PATHS: frozenset[str] = frozenset({"/api/health", "/api/auth/login", "/api/auth/logout"})


class LoginRequest(BaseModel):
    login_id: str
    password: str


class LoggedInAccount(BaseModel):
    id: int
    login_id: str
    role: Role


class Refusal(BaseModel):
    """실패한 요청의 본문. reason 으로 화면이 안내 문구를 고른다."""

    reason: str


class Locked(BaseModel):
    """잠긴 계정의 423 본문. reason 은 늘 "locked" 다."""

    reason: str
    retry_after_seconds: int


class Refused(Exception):
    """요청을 거절한다. 앱이 `{ reason }` 본문과 상태 코드로 바꿔 돌려준다."""

    def __init__(self, status_code: int, reason: str) -> None:
        super().__init__(reason)
        self.status_code: int = status_code
        self.reason: str = reason


SessionCookie = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def require_account(
    db: Annotated[Session, Depends(get_db)], krx_session: SessionCookie = None
) -> Account:
    """로그인한 계정. 로그인하지 않았으면 401, 정지된 계정이면 403."""
    account: Account | None = find_session_account(db, krx_session) if krx_session else None
    if account is None:
        raise Refused(401, "not_logged_in")
    if account.suspended:
        raise Refused(403, "suspended")
    return account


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
    set_session_cookie(response, start_session(db, account))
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
