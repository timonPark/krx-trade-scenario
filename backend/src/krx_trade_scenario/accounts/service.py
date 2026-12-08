"""계정 만들기, 로그인 확인, 현재 비밀번호 확인."""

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


def to_account(row: AccountRow) -> Account:
    return Account(id=row.id, login_id=row.login_id, role=row.role, suspended=row.suspended)


def find_account_row(db: Session, login_id: str) -> AccountRow | None:
    return db.scalars(select(AccountRow).where(AccountRow.login_id == login_id)).one_or_none()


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
    """아이디와 비밀번호가 맞으면 계정을, 아니면 None 을 돌려준다. 정지 여부는 보지 않는다."""
    row: AccountRow | None = find_account_row(db, login_id.strip())
    if row is None:
        password_matches(_UNKNOWN_ACCOUNT_HASH, password)
        return None
    return to_account(row) if password_matches(row.password_hash, password) else None


def verify_account_password(account: Account, password: str) -> bool:
    """현재 비밀번호가 맞는가. 현재 비밀번호를 받는 모든 경로가 이것으로 확인한다."""
    with open_db_session() as db:
        row: AccountRow | None = db.get(AccountRow, account.id)
        return row is not None and password_matches(row.password_hash, password)
