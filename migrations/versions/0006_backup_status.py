"""Keep one operational backup summary."""
from alembic import op

revision = '0006'
down_revision = '0005'


def upgrade() -> None:
    op.execute("""CREATE TABLE backup_status (
        singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
        last_success timestamptz, failed boolean NOT NULL DEFAULT false,
        daily_date date, protected text,
        created_at timestamptz NOT NULL DEFAULT now()
    )""")
    op.execute('INSERT INTO backup_status(singleton) VALUES(true)')


def downgrade() -> None:
    op.execute('DROP TABLE backup_status')
