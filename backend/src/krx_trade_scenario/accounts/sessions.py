"""로그인 세션. 쿠키에는 무작위 토큰을, 저장소에는 그 토큰의 HMAC 값만 둔다."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow, SessionRow
from krx_trade_scenario.accounts.service import Account, to_account
from krx_trade_scenario.accounts.session_toss import forget_session_toss, hold_session_toss
from krx_trade_scenario.accounts.toss_key import UnlockedToss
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
    """만료되지 않은 세션의 계정. 세션·계정이 없거나 만료면 None 이고 그 세션의 토스 키를 지운다."""
    row: SessionRow | None = db.get(SessionRow, session_key(token))
    live: bool = row is not None and row.expires_at > utc_now()
    account_row: AccountRow | None = db.get(AccountRow, row.account_id) if live and row else None
    if account_row is None:
        forget_session_toss(session_key(token))
        return None
    return to_account(account_row)


def end_session(db: Session, token: str) -> None:
    db.execute(delete(SessionRow).where(SessionRow.id == session_key(token)))
    db.commit()
    forget_session_toss(session_key(token))


def keep_session_toss(db: Session, token: str, account_id: int, unlocked: UnlockedToss) -> None:
    """그 세션이 끝날 때까지 풀린 토스 키를 메모리에 둔다. 세션이 없으면 두지 않는다."""
    row: SessionRow | None = db.get(SessionRow, session_key(token))
    if row is not None:
        hold_session_toss(row.id, account_id, unlocked, row.expires_at)
