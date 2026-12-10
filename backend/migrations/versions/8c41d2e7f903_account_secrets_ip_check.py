"""account secrets ip check

Revision ID: 8c41d2e7f903
Revises: 5b3e9f1c2a47
Create Date: 2026-12-10 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "8c41d2e7f903"
down_revision: str | Sequence[str] | None = "5b3e9f1c2a47"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLUMNS: tuple[tuple[str, sa.types.TypeEngine], ...] = (
    ("ip_address", sa.Text()),
    ("ip_allowed", sa.Boolean()),
    ("ip_checked_at", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    """Upgrade schema."""
    name: str
    column_type: sa.types.TypeEngine
    for name, column_type in COLUMNS:
        op.add_column("account_secrets", sa.Column(name, column_type, nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    name: str
    for name, _ in reversed(COLUMNS):
        op.drop_column("account_secrets", name)
