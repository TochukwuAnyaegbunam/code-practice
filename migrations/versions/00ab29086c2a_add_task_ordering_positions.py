from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '00ab29086c2a'
down_revision: Union[str, Sequence[str], None] = '564c91b5eb88'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("tasks", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "position",
                sa.Integer(),
                server_default="0",
                nullable=False,
            )
        )

        batch_op.create_index(
            "ix_tasks_list_parent_position",
            ["list_id", "parent_task_id", "position", "id"],
            unique=False,
        )

    op.execute(
        sa.text(
            """
            WITH ranked_tasks AS (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        PARTITION BY list_id, parent_task_id
                        ORDER BY created_at, id
                    ) - 1 AS task_position
                FROM tasks
                WHERE list_id IS NOT NULL
            )
            UPDATE tasks
            SET position = (
                SELECT ranked_tasks.task_position
                FROM ranked_tasks
                WHERE ranked_tasks.id = tasks.id
            )
            WHERE list_id IS NOT NULL
            """
        )
    )


def downgrade() -> None:
    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.drop_index('ix_tasks_list_parent_position')
        batch_op.drop_column('position')
