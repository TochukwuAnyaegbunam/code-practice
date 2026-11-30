from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '71fef3155cc4'
down_revision: Union[str, Sequence[str], None] = 'cbb41919d17a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("status_new", sa.String(20), nullable=True),
    )
    op.execute(
        sa.text(
            """
            UPDATE tasks
            SET status_new = CASE
                WHEN "Status" = 1 THEN 'resolved'
                ELSE 'pending'
            END
            """
        )
    )

    with op.batch_alter_table("tasks") as batch:
        batch.drop_column("Status")
        batch.alter_column(
            "status_new",
            new_column_name="Status",
            existing_type=sa.String(20),
            existing_nullable=True,
            nullable=False,
            server_default="pending",
        )

        batch.create_check_constraint(
            "ck_tasks_status",
            "Status IN ('pending', 'in_progress', 'resolved', 'postponed')",
        )

def downgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("status_old", sa.Boolean(), nullable=True),
    )
    op.execute(
        sa.text(
            """
            UPDATE tasks
            SET status_old = CASE
                WHEN "Status" = 'resolved' THEN 1
                ELSE 0
            END
            """
        )
    )

    with op.batch_alter_table("tasks") as batch:
        batch.drop_constraint(
            "ck_tasks_status",
            type_="check",
        )

        batch.drop_column("Status")
        batch.alter_column(
            "status_old",
            new_column_name="Status",
            existing_type=sa.Boolean(),
            existing_nullable=True,
            nullable=False,
        )