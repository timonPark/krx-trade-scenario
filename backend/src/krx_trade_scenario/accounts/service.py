"""계정 만들기, 로그인 확인, 현재 비밀번호 확인과 로그인 잠금."""

import math
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.accounts.passwords import hash_password, password_matches
from krx_trade_scenario.db import open_db_session

Role = Literal["user", "admin"]
MIN_PASSWORD_LENGTH: int = 8
MAX_LOGIN_ID_LENGTH: int = 64
# 로그인과 현재 비밀번호를 합쳐 이만큼 연속으로 틀리면 LOCK_DURATION 동안 잠근다.
MAX_FAILED_LOGINS: int = 5
LOCK_DURATION: timedelta = timedelta(minutes=10)
# 없는 아이디에도 같은 시간이 걸리도록 비교할 해시.
# 아이디가 있는지 응답 시간으로 드러나지 않게 한다.
_UNKNOWN_ACCOUNT_HASH: str = hash_password("없는 계정의 비교용 비밀번호")


class Account(BaseModel):
    """로그인한 계정. 비밀번호 해시는 담지 않는다."""

    id: int
    login_id: str
    role: Role
    suspended: bool


class AccountInputError(ValueError):
    """계정을 만들 수 없는 입력. 메시지를 그대로 사용자에게 보여 준다."""


class AccountLocked(Exception):
    """잠긴 계정. 비밀번호가 맞아도 던진다. 앱이 423 으로 바꿔 돌려준다."""

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(f"{retry_after_seconds}초 뒤에 풀린다")
        self.retry_after_seconds: int = retry_after_seconds


def to_account(row: AccountRow) -> Account:
    return Account(id=row.id, login_id=row.login_id, role=row.role, suspended=row.suspended)


def find_account_row(db: Session, login_id: str) -> AccountRow | None:
    return db.scalars(select(AccountRow).where(AccountRow.login_id == login_id)).one_or_none()


def find_account_row_for_update(db: Session, login_id: str) -> AccountRow | None:
    """비밀번호 확인이 끝날 때까지 다른 시도가 기다리도록 행을 잡고 읽는다."""
    return db.scalars(
        select(AccountRow).where(AccountRow.login_id == login_id).with_for_update()
    ).one_or_none()


def raise_if_locked(row: AccountRow, now: datetime) -> None:
    if row.locked_until is not None and row.locked_until > now:
        raise AccountLocked(math.ceil((row.locked_until - now).total_seconds()))


def record_password_result(row: AccountRow, matched: bool, now: datetime) -> None:
    """맞으면 횟수를 0 으로, 틀리면 하나 늘리고 MAX_FAILED_LOGINS 에 닿으면 잠근다."""
    if matched:
        row.failed_logins = 0
        return
    row.failed_logins += 1
    if row.failed_logins >= MAX_FAILED_LOGINS:
        row.failed_logins = 0
        row.locked_until = now + LOCK_DURATION


def check_password_with_lock(db: Session, row: AccountRow, password: str) -> bool:
    """비밀번호를 확인하고 틀린 횟수를 저장한다. 잠긴 동안에는 비교도 세기도 하지 않는다.

    row 는 FOR UPDATE 로 읽은 행이어야 한다. 동시에 온 시도가 횟수를 덮어쓰지 않는다.
    """
    now: datetime = datetime.now(UTC)
    raise_if_locked(row, now)
    matched: bool = password_matches(row.password_hash, password)
    record_password_result(row, matched, now)
    db.commit()
    return matched


def check_new_account(db: Session, login_id: str, password: str) -> None:
    if login_id == "":
        raise AccountInputError("아이디를 입력하세요.")
    if len(login_id) > MAX_LOGIN_ID_LENGTH:
        raise AccountInputError(f"아이디는 {MAX_LOGIN_ID_LENGTH}자까지입니다.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AccountInputError(f"비밀번호는 {MIN_PASSWORD_LENGTH}자 이상이어야 합니다.")
    if find_account_row(db, login_id) is not None:
        raise AccountInputError(f"아이디 {login_id} 는 이미 있습니다.")


def create_account(db: Session, login_id: str, password: str, role: Role) -> Account:
    login_id = login_id.strip()
    check_new_account(db, login_id, password)
    row: AccountRow = AccountRow(
        login_id=login_id, password_hash=hash_password(password), role=role, suspended=False
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AccountInputError(f"아이디 {login_id} 는 이미 있습니다.") from error
    return to_account(row)


def authenticate(db: Session, login_id: str, password: str) -> Account | None:
    """아이디와 비밀번호가 맞으면 계정을, 아니면 None 을 돌려준다. 정지 여부는 보지 않는다.

    잠긴 계정이면 AccountLocked. 없는 아이디는 세지 않는다.
    """
    row: AccountRow | None = find_account_row_for_update(db, login_id.strip())
    if row is None:
        password_matches(_UNKNOWN_ACCOUNT_HASH, password)
        return None
    return to_account(row) if check_password_with_lock(db, row, password) else None


def verify_account_password(account: Account, password: str) -> bool:
    """현재 비밀번호가 맞는가. 현재 비밀번호를 받는 모든 경로가 이것으로 확인한다.

    틀린 시도는 로그인과 같은 횟수에 센다. 잠긴 계정이면 AccountLocked.
    """
    with open_db_session() as db:
        row: AccountRow | None = db.get(AccountRow, account.id, with_for_update=True)
        return row is not None and check_password_with_lock(db, row, password)
