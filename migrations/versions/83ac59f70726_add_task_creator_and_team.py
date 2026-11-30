from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '83ac59f70726'
down_revision: Union[str, Sequence[str], None] = 'f30f437a1248'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.add_column(
            sa.Column("creator_id", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("team_id", sa.Integer(), nullable=True)
        )

    op.execute(
        sa.text("UPDATE tasks SET creator_id = user_id")
    )

    with op.batch_alter_table("tasks") as batch_op:
        batch_op.alter_column(
            "creator_id",
            existing_type=sa.Integer(),
            nullable=False,
        )

        batch_op.create_foreign_key(
            "fk_tasks_creator_id_users",
            "users",
            ["creator_id"],
            ["id"],
        )
        batch_op.create_foreign_key(
            "fk_tasks_team_id_teams",
            "teams",
            ["team_id"],
            ["id"],
        )

        batch_op.create_index(
            "ix_tasks_creator_id",
            ["creator_id"],
        )
        batch_op.create_index(
            "ix_tasks_team_id",
            ["team_id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.drop_index("ix_tasks_team_id")
        batch_op.drop_index("ix_tasks_creator_id")

        batch_op.drop_constraint(
            "fk_tasks_team_id_teams",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_tasks_creator_id_users",
            type_="foreignkey",
        )

        batch_op.drop_column("team_id")
        batch_op.drop_column("creator_id")