from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '68252258cf8d'
down_revision: Union[str, Sequence[str], None] = 'fae000fbda0f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table('attachment_cleanup_jobs',
    sa.Column('storage_key', sa.String(length=32), nullable=False),
    sa.Column('available_at', sa.BigInteger(), nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('last_error', sa.Text(), nullable=True),
    sa.CheckConstraint('attempts >= 0', name='ck_attachment_cleanup_jobs_attempts'),
    sa.PrimaryKeyConstraint('storage_key')
    )
    with op.batch_alter_table('attachment_cleanup_jobs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_attachment_cleanup_jobs_available_at'), ['available_at'], unique=False)

    op.create_table('task_attachments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('task_id', sa.Integer(), nullable=False),
    sa.Column('uploader_id', sa.Integer(), nullable=False),
    sa.Column('storage_key', sa.String(length=32), nullable=False),
    sa.Column('original_filename', sa.String(length=255), nullable=False),
    sa.Column('content_type', sa.String(length=127), nullable=False),
    sa.Column('size_bytes', sa.BigInteger(), nullable=False),
    sa.Column('created_at', sa.BigInteger(), server_default=sa.text("(CAST(strftime('%s', 'now') AS INTEGER))"), nullable=False),
    sa.CheckConstraint('size_bytes > 0 AND size_bytes <= 10485760', name='ck_task_attachments_size'),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], name='fk_task_attachments_task_id_tasks', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['uploader_id'], ['users.id'], name='fk_task_attachments_uploader_id_users', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('storage_key'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('task_attachments', schema=None) as batch_op:
        batch_op.create_index('ix_task_attachments_task_created_id', ['task_id', 'created_at', 'id'], unique=False)
        batch_op.create_index(batch_op.f('ix_task_attachments_uploader_id'), ['uploader_id'], unique=False)

def downgrade() -> None:
    with op.batch_alter_table('task_attachments', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_task_attachments_uploader_id'))
        batch_op.drop_index('ix_task_attachments_task_created_id')

    op.drop_table('task_attachments')
    with op.batch_alter_table('attachment_cleanup_jobs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_attachment_cleanup_jobs_available_at'))

    op.drop_table('attachment_cleanup_jobs')