"""로그인 세션마다 풀어 둔 토스 키. 프로세스 메모리에만 있다 (REQUIREMENTS 6장 "토스 키 보관").

로그인할 때 그 비밀번호로 풀어 넣고, 로그아웃·세션 만료·서버 재시작이면 사라진다. 화면의 조회용이고,
M6 에서 실행 때 푸는 켜진 전략의 키와는 따로다.
"""

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime

from krx_trade_scenario.accounts.toss_key import UnlockedToss


@dataclass(frozen=True)
class SessionToss:
    account_id: int
    unlocked: UnlockedToss = field(repr=False)
    expires_at: datetime


class TossKeyLocked(Exception):
    """계정에 토스 키는 있으나 이 세션의 메모리에 없다 (서버를 다시 켰다). 다시 로그인해야 한다."""


_held: dict[str, SessionToss] = {}
_lock: threading.Lock = threading.Lock()


def drop_expired(now: datetime) -> None:
    """끝난 세션의 키를 뺀다. _lock 을 쥔 채로 부른다."""
    for session_id in [sid for sid, held in _held.items() if held.expires_at <= now]:
        del _held[session_id]


def hold_session_toss(
    session_id: str, account_id: int, unlocked: UnlockedToss, expires_at: datetime
) -> None:
    """그 세션에 풀린 키를 둔다. 세션이 끝나는 시각에 요청이 없어도 지운다."""
    with _lock:
        drop_expired(datetime.now(UTC))
        _held[session_id] = SessionToss(account_id, unlocked, expires_at)
    forget_when_expired(session_id, expires_at)


def forget_when_expired(session_id: str, expires_at: datetime) -> None:
    """세션이 끝나는 시각에 그 키를 지우는 타이머. 서버가 꺼지면 함께 사라진다."""
    seconds: float = max((expires_at - datetime.now(UTC)).total_seconds(), 0.0)
    timer: threading.Timer = threading.Timer(seconds, forget_expired_session_toss)
    timer.daemon = True
    timer.start()


def replace_account_toss(account_id: int, unlocked: UnlockedToss) -> None:
    """키를 바꾸면 그 계정의 모든 세션이 새 키를 쓴다. 앞의 키는 토스가 받지 않을 수 있다."""
    with _lock:
        for session_id, held in list(_held.items()):
            if held.account_id == account_id:
                _held[session_id] = SessionToss(account_id, unlocked, held.expires_at)


def find_session_toss(session_id: str, account_id: int) -> UnlockedToss | None:
    """그 세션에 둔 그 계정의 키. 없거나 세션이 끝났으면 None."""
    with _lock:
        held: SessionToss | None = _held.get(session_id)
    if held is None or held.account_id != account_id or held.expires_at <= datetime.now(UTC):
        return None
    return held.unlocked


def forget_expired_session_toss() -> None:
    """끝난 세션의 키를 지운다. 쿠키가 만료되면 그 세션은 다시 불리지 않으므로 요청마다 치운다."""
    with _lock:
        drop_expired(datetime.now(UTC))


def has_session_toss(session_id: str) -> bool:
    """그 세션의 키가 메모리에 있는가. 테스트가 쓴다."""
    with _lock:
        return session_id in _held


def forget_session_toss(session_id: str) -> None:
    with _lock:
        _held.pop(session_id, None)


def forget_all_session_toss() -> None:
    """서버를 다시 켠 것과 같다. 테스트가 쓴다."""
    with _lock:
        _held.clear()
