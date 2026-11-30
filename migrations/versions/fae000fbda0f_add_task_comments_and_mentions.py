from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'fae000fbda0f'
down_revision: Union[str, Sequence[str], None] = '4b653aea40c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('task_comments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('task_id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.BigInteger(), server_default=sa.text("(CAST(strftime('%s', 'now') AS INTEGER))"), nullable=False),
    sa.Column('updated_at', sa.BigInteger(), server_default=sa.text("(CAST(strftime('%s', 'now') AS INTEGER))"), nullable=False),
    sa.CheckConstraint('length(trim(body)) >= 1 AND length(body) <= 5000', name='ck_task_comments_body_length'),
    sa.CheckConstraint('version >= 0', name='ck_task_comments_version'),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name='fk_task_comments_author_id_users', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], name='fk_task_comments_task_id_tasks', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('task_comments', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_task_comments_author_id'), ['author_id'], unique=False)
        batch_op.create_index('ix_task_comments_task_created_id', ['task_id', 'created_at', 'id'], unique=False)

    op.create_table('task_comment_mentions',
    sa.Column('comment_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['comment_id'], ['task_comments.id'], name='fk_comment_mentions_comment_id_task_comments', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_comment_mentions_user_id_users', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('comment_id', 'user_id')
    )
    with op.batch_alter_table('task_comment_mentions', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_task_comment_mentions_user_id'), ['user_id'], unique=False)

def downgrade() -> None:
    with op.batch_alter_table('task_comment_mentions', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_task_comment_mentions_user_id'))

    op.drop_table('task_comment_mentions')
    with op.batch_alter_table('task_comments', schema=None) as batch_op:
        batch_op.drop_index('ix_task_comments_task_created_id')
        batch_op.drop_index(batch_op.f('ix_task_comments_author_id'))

    op.drop_table('task_comments')