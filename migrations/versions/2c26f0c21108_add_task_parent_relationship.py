from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '2c26f0c21108'
down_revision: Union[str, Sequence[str], None] = '68252258cf8d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def check_rebuild_connection() -> None:
    connection = op.get_bind()

    if connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError(
            "This SQLite rebuild requires foreign_keys=OFF "
            "on the Alembic connection before its transaction starts."
        )

    if connection.exec_driver_sql(
        "PRAGMA foreign_key_check"
    ).first() is not None:
        raise RuntimeError(
            "Fix existing foreign-key violations before this migration."
        )


def upgrade() -> None:
    check_rebuild_connection()

    with op.batch_alter_table("tasks", recreate="always") as batch:
        batch.add_column(
            sa.Column(
                "parent_task_id",
                sa.Integer(),
                nullable=True,
            )
        )

        batch.create_foreign_key(
            "fk_tasks_parent_task_id_tasks",
            "tasks",
            ["parent_task_id"],
            ["id"],
            ondelete="CASCADE",
        )

        batch.create_check_constraint(
            "ck_tasks_parent_not_self",
            "parent_task_id IS NULL OR parent_task_id != id",
        )

        batch.create_index(
            "ix_tasks_parent_task_id",
            ["parent_task_id"],
        )


def downgrade() -> None:
    check_rebuild_connection()

    with op.batch_alter_table("tasks", recreate="always") as batch:
        batch.drop_index("ix_tasks_parent_task_id")

        batch.drop_constraint(
            "ck_tasks_parent_not_self",
            type_="check",
        )

        batch.drop_constraint(
            "fk_tasks_parent_task_id_tasks",
            type_="foreignkey",
        )

        batch.drop_column("parent_task_id")