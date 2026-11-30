"""Separate task creator history from transferable ownership.

Existing creator IDs are the best available history; previous transfers may have
overwritten the original author. Downgrade restores the legacy ownership field.
"""

from alembic import op
import sqlalchemy as sa


revision = "74c62dd2cec6"
down_revision = "6a42b5b4351d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    missing_owners = op.get_bind().scalar(sa.text(
        "SELECT COUNT(*) FROM tasks AS task "
        "LEFT JOIN users AS account ON account.id = task.creator_id "
        "WHERE account.id IS NULL"
    ))

    if missing_owners:
        raise RuntimeError(
            "Tasks reference missing owners. Resolve those records before migrating."
        )

    op.add_column("tasks", sa.Column("owner_id", sa.Integer(), nullable=True))
    op.execute(sa.text("UPDATE tasks SET owner_id = creator_id"))

    with op.batch_alter_table("tasks") as batch_op:
        batch_op.drop_constraint("fk_tasks_creator_id_users", type_="foreignkey")
        batch_op.alter_column("creator_id", existing_type=sa.Integer(), nullable=True)
        batch_op.alter_column("owner_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            "fk_tasks_creator_id_users", "users", ["creator_id"], ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_tasks_owner_id_users", "users", ["owner_id"], ["id"],
        )
        batch_op.create_index("ix_tasks_owner_id", ["owner_id"])


def downgrade() -> None:
    # The old schema has one field for both concepts; preserve current ownership.
    op.execute(sa.text("UPDATE tasks SET creator_id = owner_id"))

    with op.batch_alter_table("tasks") as batch_op:
        batch_op.drop_constraint("fk_tasks_creator_id_users", type_="foreignkey")
        batch_op.alter_column("creator_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key(
            "fk_tasks_creator_id_users", "users", ["creator_id"], ["id"],
        )
        batch_op.drop_index("ix_tasks_owner_id")
        batch_op.drop_constraint("fk_tasks_owner_id_users", type_="foreignkey")
        batch_op.drop_column("owner_id")
