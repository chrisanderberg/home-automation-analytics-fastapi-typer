"""Create control and evaluation definitions."""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None


def upgrade() -> None:
    op.create_table('controls',
        sa.Column('id', sa.Text(), primary_key=True),
        sa.Column('name', sa.Text()), sa.Column('description', sa.Text()),
        sa.CheckConstraint("id ~ '^[A-Za-z0-9][A-Za-z0-9_-]*$'", name='controls_identifier'))
    for table in ('models', 'conditions', 'variants'):
        op.create_table(table,
            sa.Column('control_id', sa.Text(), sa.ForeignKey('controls.id'), primary_key=True),
            sa.Column('id', sa.Text(), primary_key=True),
            sa.Column('name', sa.Text()), sa.Column('description', sa.Text()),
            sa.CheckConstraint("id ~ '^[A-Za-z0-9][A-Za-z0-9_-]*$'", name=f'{table}_identifier'))


def downgrade() -> None:
    for table in ('variants', 'conditions', 'models', 'controls'):
        op.drop_table(table)
