from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '5879f92160c8'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("username",sa.String(20),nullable=False),
        sa.Column("password",sa.String(20),nullable=False),
        sa.UniqueConstraint("username")
    )

    op.create_table(
        "tasks",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("Name",sa.String(20),nullable=False),
        sa.Column("Description",sa.Text(),nullable=False),
        sa.Column("Status",sa.Boolean(),nullable=False),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False
        ),
    )

    op.create_index("ix_task_user_id","tasks",["user_id"])


def downgrade() -> None:
    op.drop_index("ix_tasks_user_id",table_name="tasks")
    op.drop_table("tasks")
    op.drop_table("users")