"""add rule_runs table and run_id to findings

Revision ID: f975f37f216b
Revises: 406bc2d08784
Create Date: 2026-05-15 12:02:34.045295

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f975f37f216b'
down_revision: Union[str, None] = '406bc2d08784'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'rule_runs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rules_loaded', sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.add_column('rule_findings', sa.Column('run_id', sa.UUID(), nullable=True))
    op.create_foreign_key('fk_rule_findings_run_id', 'rule_findings', 'rule_runs', ['run_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('fk_rule_findings_run_id', 'rule_findings', type_='foreignkey')
    op.drop_column('rule_findings', 'run_id')
    op.drop_table('rule_runs')
