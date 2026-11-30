from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '6a42b5b4351d'
down_revision: Union[str, Sequence[str], None] = '3ef989dc951a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.create_table('task_lists',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('owner_id', sa.Integer(), nullable=True),
    sa.Column('team_id', sa.Integer(), nullable=True),
    sa.Column('archived_at', sa.BigInteger(), nullable=True),
    sa.Column('version', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.Column('updated_at', sa.BigInteger(), nullable=False),
    sa.CheckConstraint('(owner_id IS NOT NULL AND team_id IS NULL) OR (owner_id IS NULL AND team_id IS NOT NULL)', name='ck_task_lists_owner_scope'),
    sa.CheckConstraint('version >= 0', name='ck_task_lists_version'),
    sa.ForeignKeyConstraint(['owner_id'], ['users.id'], name='fk_task_lists_owner_id_users'),
    sa.ForeignKeyConstraint(['team_id'], ['teams.id'], name='fk_task_lists_team_id_teams'),
    sa.PrimaryKeyConstraint('id'),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('task_lists', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_task_lists_owner_id'), ['owner_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_task_lists_team_id'), ['team_id'], unique=False)

    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.add_column(sa.Column('list_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_tasks_list_id'), ['list_id'], unique=False)
        batch_op.create_foreign_key('fk_tasks_list_id_task_lists', 'task_lists', ['list_id'], ['id'], ondelete='CASCADE')

def downgrade() -> None:
    with op.batch_alter_table('tasks', schema=None) as batch_op:
        batch_op.drop_constraint('fk_tasks_list_id_task_lists', type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_tasks_list_id'))
        batch_op.drop_column('list_id')

    with op.batch_alter_table('task_lists', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_task_lists_team_id'))
        batch_op.drop_index(batch_op.f('ix_task_lists_owner_id'))

    op.drop_table('task_lists')