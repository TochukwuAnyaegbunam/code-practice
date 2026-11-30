from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '4406820892af'
down_revision: Union[str, Sequence[str], None] = 'fb2b942b751e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('display_name', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('avatar_key', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('timezone', sa.String(length=64), server_default='UTC', nullable=False))
        batch_op.add_column(sa.Column('email_notifications', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('in_app_notifications', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('task_reminders', sa.Boolean(), server_default='0', nullable=False))

def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('task_reminders')
        batch_op.drop_column('in_app_notifications')
        batch_op.drop_column('email_notifications')
        batch_op.drop_column('timezone')
        batch_op.drop_column('avatar_key')
        batch_op.drop_column('display_name')