"""account secrets toss key

Revision ID: 5b3e9f1c2a47
Revises: d868eb0abc53
Create Date: 2026-12-10 13:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5b3e9f1c2a47"
down_revision: str | Sequence[str] | None = "d868eb0abc53"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLUMNS: tuple[tuple[str, sa.types.TypeEngine], ...] = (
    ("toss_key_encrypted", sa.LargeBinary()),
    ("toss_data_key_wrapped", sa.LargeBinary()),
    ("salt", sa.LargeBinary()),
    ("toss_account_seq", sa.Integer()),
    ("brokerage_account", sa.Text()),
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
