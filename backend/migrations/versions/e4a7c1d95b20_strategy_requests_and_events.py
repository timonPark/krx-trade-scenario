"""strategy requests and events

Revision ID: e4a7c1d95b20
Revises: 8c41d2e7f903
Create Date: 2026-12-23 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "e4a7c1d95b20"
down_revision: str | Sequence[str] | None = "8c41d2e7f903"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 앱이 테이블의 주인으로 붙어 권한을 빼도 막지 못하므로 트리거로 막는다.
REFUSE_CHANGE: str = """
CREATE FUNCTION refuse_event_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '실행 기록(events)은 추가만 할 수 있다';
END
$$
"""
EVENTS_ADD_ONLY: str = """
CREATE TRIGGER events_add_only BEFORE UPDATE OR DELETE ON events
FOR EACH ROW EXECUTE FUNCTION refuse_event_change()
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "strategy_requests",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("account_id", sa.BigInteger(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("stock_code", sa.String(length=6), nullable=False),
        sa.Column("stock_name", sa.Text(), nullable=True),
        sa.Column("stock_themes", JSONB(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_strategy_requests_account_id", "strategy_requests", ["account_id"])
    op.create_table(
        "events",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("account_id", sa.BigInteger(), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column(
            "request_id", sa.BigInteger(), sa.ForeignKey("strategy_requests.id"), nullable=True
        ),
        sa.Column("strategy_id", sa.BigInteger(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("content", JSONB(), nullable=False),
    )
    op.create_index("ix_events_account_id", "events", ["account_id"])
    op.create_index("ix_events_request_id", "events", ["request_id"])
    op.execute(REFUSE_CHANGE)
    op.execute(EVENTS_ADD_ONLY)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("events")
    op.execute("DROP FUNCTION refuse_event_change()")
    op.drop_table("strategy_requests")
