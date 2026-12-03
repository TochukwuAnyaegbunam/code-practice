from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '564c91b5eb88'
down_revision: Union[str, Sequence[str], None] = '2c26f0c21108'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table('labels',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('name_key', sa.String(length=300), nullable=False),
    sa.Column('color', sa.String(length=7), server_default='#64748B', nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=True),
    sa.Column('team_id', sa.Integer(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.Column('updated_at', sa.BigInteger(), nullable=False),
    sa.CheckConstraint('(owner_id IS NOT NULL AND team_id IS NULL) OR (owner_id IS NULL AND team_id IS NOT NULL)', name='ck_labels_single_scope'),
    sa.CheckConstraint('version >= 0', name='ck_labels_version'),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name='fk_labels_owner_id_users', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name='fk_labels_team_id_teams', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('owner_id', 'name_key', name='uq_labels_owner_name_key'),
    sa.UniqueConstraint('team_id', 'name_key', name='uq_labels_team_name_key'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('labels', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_labels_owner_id'), ['owner_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_labels_team_id'), ['team_id'], unique=False)

    op.create_table('task_labels',
    sa.Column('task_id', sa.Integer(), nullable=False),
    sa.Column('label_id', sa.Integer(), nullable=False),
    sa.Column('added_by_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['added_by_id'], ['users.id'], name='fk_task_labels_added_by_id_users', ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['label_id'], ['labels.id'], name='fk_task_labels_label_id_labels', ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], name='fk_task_labels_task_id_tasks', ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('task_id', 'label_id')
    )
    with op.batch_alter_table('task_labels', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_task_labels_added_by_id'), ['added_by_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_task_labels_label_id'), ['label_id'], unique=False)

def downgrade() -> None:
    with op.batch_alter_table('task_labels', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_task_labels_label_id'))
        batch_op.drop_index(batch_op.f('ix_task_labels_added_by_id'))

    op.drop_table('task_labels')
    with op.batch_alter_table('labels', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_labels_team_id'))
        batch_op.drop_index(batch_op.f('ix_labels_owner_id'))

    op.drop_table('labels')