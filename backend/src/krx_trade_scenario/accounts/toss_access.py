"""토스 키를 꺼내는 길 세 가지. API 와 승인·실행은 앞의 둘만 쓴다 (#150).

- 비밀번호를 묻지 않는 조회: 로그인할 때 풀어 둔 이 세션의 키.
- 현재 비밀번호를 다시 받는 요청: 비밀번호를 확인한 뒤(틀리면 잠금 횟수에 센다) 세션의 키,
  없으면(서버를 다시 켬) 그 비밀번호로 저장된 키를 푼다.
- 뒤에서 도는 판정: 단계마다 held_toss 로 요청한 세션의 키를 꺼낸다. 없으면 판정을 멈춘다 (#167).
세션 쿠키를 세션 id 로 바꾸는 것도 여기서 한다.
"""

from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.service import Account
from krx_trade_scenario.accounts.session_toss import TossKeyLocked, find_session_toss
from krx_trade_scenario.accounts.sessions import session_key
from krx_trade_scenario.accounts.toss_key import (
    TossKeyMissing,
    UnlockedToss,
    find_brokerage_account,
    open_saved_toss,
    require_password,
)


def held_toss(session_token: str | None, account: Account) -> UnlockedToss | None:
    """그 세션에 풀어 둔 그 계정의 키. 세션이 없거나 끝났으면 None."""
    if session_token is None:
        return None
    return find_session_toss(session_key(session_token), account.id)


def toss_for_session(db: Session, session_token: str | None, account: Account) -> UnlockedToss:
    """비밀번호를 묻지 않는 조회의 키.

    키를 넣지 않은 계정이면 TossKeyMissing (409 no_toss_key), 키는 있으나 이 세션의 메모리에
    없으면(서버를 다시 켬) TossKeyLocked (409 toss_key_locked).
    """
    unlocked: UnlockedToss | None = held_toss(session_token, account)
    if unlocked is not None:
        return unlocked
    if find_brokerage_account(db, account.id) is None:
        raise TossKeyMissing()
    raise TossKeyLocked()


def toss_with_password(
    db: Session, session_token: str | None, account: Account, password: str
) -> UnlockedToss:
    """현재 비밀번호를 다시 받는 요청의 키.

    틀린 비밀번호는 WrongPassword (잠금 횟수에 센다), 잠긴 계정은 AccountLocked, 넣은 키가 없으면
    TossKeyMissing. 비밀번호가 맞을 때만 키를 꺼낸다.
    """
    require_password(account, password)
    unlocked: UnlockedToss | None = held_toss(session_token, account)
    unlocked = unlocked or open_saved_toss(db, account.id, password)
    if unlocked is None:
        raise TossKeyMissing()
    return unlocked
