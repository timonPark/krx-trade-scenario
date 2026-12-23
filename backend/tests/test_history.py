"""실행 기록: 추가만 되고, 계정 조건으로만 읽힌다."""

from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from krx_trade_scenario.accounts.models import AccountRow
from krx_trade_scenario.history.events import add_event, list_request_events
from krx_trade_scenario.writability.models import StrategyRequestRow

ASKED_AT: datetime = datetime(2026, 12, 11, 1, 0, tzinfo=UTC)


def save_request_with_event(db: Session, account_id: int) -> StrategyRequestRow:
    request: StrategyRequestRow = StrategyRequestRow(
        account_id=account_id, stock_code="068270", status="judging", requested_at=ASKED_AT
    )
    db.add(request)
    db.flush()
    add_event(db, account_id, request.id, "strategy_requested", "user", {"stock_code": "068270"})
    db.commit()
    return request


@pytest.mark.parametrize("statement", ["UPDATE events SET kind = 'x'", "DELETE FROM events"])
def test_events_cannot_be_changed_or_deleted(
    db: Session, make_account: Callable[..., AccountRow], statement: str
) -> None:
    account: AccountRow = make_account("jiho")
    request: StrategyRequestRow = save_request_with_event(db, account.id)

    with pytest.raises(DBAPIError, match="추가만"):
        db.execute(text(statement))
    db.rollback()

    kinds: list[str] = [e.kind for e in list_request_events(db, account.id, request.id)]
    assert kinds == ["strategy_requested"]


def test_events_of_another_account_are_not_read(
    db: Session, make_account: Callable[..., AccountRow]
) -> None:
    owner: AccountRow = make_account("jiho")
    other: AccountRow = make_account("mina")
    request: StrategyRequestRow = save_request_with_event(db, owner.id)

    assert list_request_events(db, other.id, request.id) == []
