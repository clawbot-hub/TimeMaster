"""remove_is_user_set

Revision ID: 02778231ed1f
Revises: f91e5d397b5f
Create Date: 2026-03-14 11:38:31.435705

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '02778231ed1f'
down_revision: Union[str, Sequence[str], None] = 'f91e5d397b5f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    SQLite does not support DROP COLUMN when a CHECK constraint references the column.
    Use the table-recreation pattern instead.
    """
    with op.batch_alter_table('scheduled_slots', recreate='always') as batch_op:
        batch_op.drop_column('is_user_set')
        # Also drop the old CHECK constraint that referenced is_user_set
        batch_op.drop_constraint('ck_slots_is_user_set', type_='check')


def downgrade() -> None:
    with op.batch_alter_table('scheduled_slots', recreate='always') as batch_op:
        batch_op.add_column(sa.Column('is_user_set', sa.INTEGER(), nullable=False, server_default='0'))
