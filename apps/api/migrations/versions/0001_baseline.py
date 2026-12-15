"""baseline: empty schema placeholder (P0)

Business tables are intentionally NOT created in P0. They will be added
incrementally from P1 onward, strictly following docs/DATABASE_SCHEMA.md.

Revision ID: 0001
Revises: None
Create Date: 2026-12-15
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass