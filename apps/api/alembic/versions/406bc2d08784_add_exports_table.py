"""add exports table

Revision ID: 406bc2d08784
Revises: 0003_rule_findings
Create Date: 2026-05-15 11:57:10.173926

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '406bc2d08784'
down_revision: Union[str, None] = '0003_rule_findings'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'exports',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('status', sa.Enum('pending', 'running', 'done', 'failed', name='exportstatus'), nullable=False),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('object_key', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('exports')
