from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '4b653aea40c8'
down_revision: Union[str, Sequence[str], None] = '71fef3155cc4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def prepare_list_rebuild() -> int:
    connection = op.get_bind()

    if connection.exec_driver_sql("PRAGMA foreign_keys").scalar():
        raise RuntimeError(
            "This SQLite table rebuild requires foreign_keys=OFF "
            "on the Alembic connection before its transaction starts."
        )

    violations = connection.exec_driver_sql(
        "PRAGMA foreign_key_check"
    )

    if violations.first() is not None:
        raise RuntimeError(
            "Fix existing foreign-key violations before this migration."
        )

    sequence = connection.execute(
        sa.text(
            "SELECT seq FROM sqlite_sequence "
            "WHERE name = 'task_lists'"
        )
    ).scalar() or 0

    highest_id = connection.execute(
        sa.text("SELECT MAX(id) FROM task_lists")
    ).scalar() or 0

    return max(sequence, highest_id)


def restore_list_sequence(sequence: int) -> None:
    connection = op.get_bind()

    result = connection.execute(
        sa.text(
            "UPDATE sqlite_sequence "
            "SET seq = :sequence "
            "WHERE name = 'task_lists'"
        ),
        {"sequence": sequence},
    )

    if result.rowcount == 0:
        connection.execute(
            sa.text(
                "INSERT INTO sqlite_sequence (name, seq) "
                "VALUES ('task_lists', :sequence)"
            ),
            {"sequence": sequence},
        )


def upgrade() -> None:
    sequence = prepare_list_rebuild()

    # Remove the old restriction before filling team-list owners.
    with op.batch_alter_table(
        "task_lists",
        table_kwargs={"sqlite_autoincrement": True},
    ) as batch:
        batch.drop_constraint(
            "ck_task_lists_owner_scope",
            type_="check",
        )

    op.execute(
        sa.text(
            """
            UPDATE task_lists
            SET owner_id = (
                SELECT teams.creator_id
                FROM teams
                WHERE teams.id = task_lists.team_id
            )
            WHERE owner_id IS NULL
              AND team_id IS NOT NULL
            """
        )
    )

    with op.batch_alter_table(
        "task_lists",
        table_kwargs={"sqlite_autoincrement": True},
    ) as batch:
        batch.alter_column(
            "owner_id",
            existing_type=sa.Integer(),
            existing_nullable=True,
            nullable=False,
        )

    restore_list_sequence(sequence)

    op.create_table(
        "task_list_members",
        sa.Column(
            "list_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "role",
            sa.String(10),
            server_default="viewer",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.BigInteger(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('editor', 'viewer')",
            name="ck_task_list_members_role",
        ),
        sa.ForeignKeyConstraint(
            ["list_id"],
            ["task_lists.id"],
            name="fk_task_list_members_list_id_task_lists",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_task_list_members_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("list_id", "user_id"),
    )

    op.create_index(
        "ix_task_list_members_user_id",
        "task_list_members",
        ["user_id"],
    )

    if op.get_bind().exec_driver_sql(
        "PRAGMA foreign_key_check"
    ).first() is not None:
        raise RuntimeError("Foreign-key check failed after migration.")


def downgrade() -> None:
    sequence = prepare_list_rebuild()

    op.drop_index(
        "ix_task_list_members_user_id",
        table_name="task_list_members",
    )
    op.drop_table("task_list_members")

    with op.batch_alter_table(
        "task_lists",
        table_kwargs={"sqlite_autoincrement": True},
    ) as batch:
        batch.alter_column(
            "owner_id",
            existing_type=sa.Integer(),
            existing_nullable=False,
            nullable=True,
        )

    op.execute(
        sa.text(
            """
            UPDATE task_lists
            SET owner_id = NULL
            WHERE team_id IS NOT NULL
            """
        )
    )

    with op.batch_alter_table(
        "task_lists",
        table_kwargs={"sqlite_autoincrement": True},
    ) as batch:
        batch.create_check_constraint(
            "ck_task_lists_owner_scope",
            "(owner_id IS NOT NULL AND team_id IS NULL) OR "
            "(owner_id IS NULL AND team_id IS NOT NULL)",
        )

    restore_list_sequence(sequence)

    if op.get_bind().exec_driver_sql(
        "PRAGMA foreign_key_check"
    ).first() is not None:
        raise RuntimeError("Foreign-key check failed after downgrade.")