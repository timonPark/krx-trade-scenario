"""로그인 세션. 쿠키에는 무작위 토큰을, 저장소에는 그 토큰의 HMAC 값만 둔다."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow, SessionRow
from krx_trade_scenario.accounts.service import Account, to_account
from krx_trade_scenario.config import get_settings

SESSION_LIFETIME: timedelta = timedelta(hours=12)


def utc_now() -> datetime:
    return datetime.now(UTC)


def session_key(token: str) -> str:
    """저장소에 두는 세션 id. 세션 열쇠가 없으면 빈 열쇠로 계속하지 않고 멈춘다."""
    secret: str | None = get_settings().usable_session_secret
    if secret is None:
        raise RuntimeError("KRX_SESSION_SECRET 이 없거나 32자보다 짧습니다.")
    return hmac.new(secret.encode(), token.encode(), hashlib.sha256).hexdigest()


def delete_expired_sessions(db: Session, account_id: int) -> None:
    db.execute(
        delete(SessionRow).where(
            SessionRow.account_id == account_id, SessionRow.expires_at <= utc_now()
        )
    )


def start_session(db: Session, account: Account) -> str:
    """세션을 저장하고, 쿠키에 담을 토큰을 돌려준다."""
    token: str = secrets.token_urlsafe(32)
    delete_expired_sessions(db, account.id)
    db.add(
        SessionRow(
            id=session_key(token), account_id=account.id, expires_at=utc_now() + SESSION_LIFETIME
        )
    )
    db.commit()
    return token


def find_session_account(db: Session, token: str) -> Account | None:
    """만료되지 않은 세션의 계정. 없거나 만료됐으면 None."""
    row: SessionRow | None = db.get(SessionRow, session_key(token))
    if row is None or row.expires_at <= utc_now():
        return None
    account_row: AccountRow | None = db.get(AccountRow, row.account_id)
    return to_account(account_row) if account_row is not None else None


def end_session(db: Session, token: str) -> None:
    db.execute(delete(SessionRow).where(SessionRow.id == session_key(token)))
    db.commit()
