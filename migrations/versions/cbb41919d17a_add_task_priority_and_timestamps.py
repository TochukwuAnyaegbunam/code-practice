"""Add task priority and UTC timestamps.

Existing task creation dates were not recorded; use migration time as a baseline.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

revision = "cbb41919d17a"
down_revision = "74c62dd2cec6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    baseline = int(datetime.now(timezone.utc).timestamp())
    op.add_column("tasks", sa.Column("priority", sa.String(10), nullable=False, server_default="medium"))
    op.add_column("tasks", sa.Column("created_at", sa.BigInteger(), nullable=True))
    op.add_column("tasks", sa.Column("updated_at", sa.BigInteger(), nullable=True))
    op.execute(sa.text("UPDATE tasks SET created_at=:baseline, updated_at=:baseline").bindparams(baseline=baseline))

    with op.batch_alter_table("tasks") as batch:
        for column in ("created_at", "updated_at"):
            batch.alter_column(
                column,
                existing_type=sa.BigInteger(),
                nullable=False,
                server_default=sa.text("(CAST(strftime('%s', 'now') AS INTEGER))"),
            )
        batch.create_check_constraint(
            "ck_tasks_priority",
            "priority IN ('low', 'medium', 'high', 'urgent')",
        )


def downgrade() -> None:
    with op.batch_alter_table("tasks") as batch:
        batch.drop_constraint("ck_tasks_priority", type_="check")
        batch.drop_column("updated_at")
        batch.drop_column("created_at")
        batch.drop_column("priority")
