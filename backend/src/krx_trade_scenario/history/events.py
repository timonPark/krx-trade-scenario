"""실행 기록을 더하고 읽는다. 고치고 지우는 함수는 두지 않는다."""

from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from krx_trade_scenario.history.models import EventRow

EventKind = Literal["strategy_requested", "step_judged", "request_rejected"]
# 누가 한 일인가: 사용자, 확인기(코드). docs/workflow.md 1절.
Actor = Literal["user", "checker"]


def add_event(
    db: Session,
    account_id: int,
    request_id: int,
    kind: EventKind,
    actor: Actor,
    content: dict[str, object],
) -> None:
    """실행 기록 하나를 더한다. 저장(commit)은 부르는 쪽이 상태 변경과 함께 한다.

    content 에 토스 키나 토큰 같은 비밀을 넣지 않는다. 한 번 남으면 지울 수 없다.
    """
    db.add(
        EventRow(
            account_id=account_id,
            request_id=request_id,
            occurred_at=datetime.now(UTC),
            kind=kind,
            actor=actor,
            content=content,
        )
    )


def list_request_events(db: Session, account_id: int, request_id: int) -> list[EventRow]:
    """그 계정의 그 요청에 남은 실행 기록, 일어난 차례대로. 다른 계정의 것이면 비어 있다."""
    return list(
        db.scalars(
            select(EventRow)
            .where(EventRow.account_id == account_id, EventRow.request_id == request_id)
            .order_by(EventRow.id)
        )
    )
