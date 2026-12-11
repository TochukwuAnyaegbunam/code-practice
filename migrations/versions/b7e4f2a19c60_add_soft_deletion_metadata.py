from alembic import op
import sqlalchemy as sa


revision = "b7e4f2a19c60"
down_revision = "d979f574a0a1"
branch_labels = None
depends_on = None


TABLES = (
    "teams",
    "task_lists",
    "tasks",
    "task_comments",
    "task_attachments",
)

AUTOINCREMENT_TABLES = {"task_lists", "task_comments", "task_attachments"}

SOFT_DELETE_STATE = (
    "(deleted_at IS NULL AND purge_after IS NULL AND "
    "deleted_by_id IS NULL AND deletion_batch_id IS NULL) OR "
    "(deleted_at IS NOT NULL AND purge_after IS NOT NULL AND "
    "purge_after > deleted_at AND deletion_batch_id IS NOT NULL)"
)


def upgrade() -> None:
    for table_name in TABLES:
        table_kwargs = (
            {"sqlite_autoincrement": True}
            if table_name in AUTOINCREMENT_TABLES
            else {}
        )

        with op.batch_alter_table(
            table_name,
            table_kwargs=table_kwargs,
        ) as batch_op:
            batch_op.add_column(sa.Column("deleted_at", sa.BigInteger(), nullable=True))
            batch_op.add_column(sa.Column("purge_after", sa.BigInteger(), nullable=True))
            batch_op.add_column(sa.Column("deleted_by_id", sa.Integer(), nullable=True))
            batch_op.add_column(
                sa.Column("deletion_batch_id", sa.String(32), nullable=True)
            )
            batch_op.create_check_constraint(
                f"ck_{table_name}_soft_delete_state",
                SOFT_DELETE_STATE,
            )
            batch_op.create_index(
                f"ix_{table_name}_purge_after",
                ["purge_after"],
            )
            batch_op.create_index(
                f"ix_{table_name}_deletion_batch_id",
                ["deletion_batch_id"],
            )


def downgrade() -> None:
    for table_name in reversed(TABLES):
        table_kwargs = (
            {"sqlite_autoincrement": True}
            if table_name in AUTOINCREMENT_TABLES
            else {}
        )

        with op.batch_alter_table(
            table_name,
            table_kwargs=table_kwargs,
        ) as batch_op:
            batch_op.drop_index(f"ix_{table_name}_deletion_batch_id")
            batch_op.drop_index(f"ix_{table_name}_purge_after")
            batch_op.drop_constraint(
                f"ck_{table_name}_soft_delete_state",
                type_="check",
            )
            batch_op.drop_column("deletion_batch_id")
            batch_op.drop_column("deleted_by_id")
            batch_op.drop_column("purge_after")
            batch_op.drop_column("deleted_at")
