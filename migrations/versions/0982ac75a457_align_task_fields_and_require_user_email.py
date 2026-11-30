from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '0982ac75a457'
down_revision: Union[str, Sequence[str], None] = 'ba4455102f6a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    connection=op.get_bind()

    missing_emails=connection.execute(
        sa.text("SELECT COUNT(*) FROM users WHERE email IS NULL")
    ).scalar_one()

    if missing_emails:
        raise RuntimeError(
            "Existing users need an email address before email can be required"
        )

    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.alter_column('Description',
               existing_type=sa.TEXT(),
               nullable=True)
        batch_op.drop_index(batch_op.f('ix_task_user_id'))
        batch_op.create_index(batch_op.f('ix_tasks_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column('email',
               existing_type=sa.VARCHAR(length=254),
               nullable=False)

def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.alter_column('email',
               existing_type=sa.VARCHAR(length=254),
               nullable=True)

    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_tasks_user_id'))
        batch_op.create_index(batch_op.f('ix_task_user_id'), ['user_id'], unique=False)
        batch_op.alter_column('Description',
               existing_type=sa.TEXT(),
               nullable=False)
