"""rascunho -> obrigacao (link para os agentes por setor)

Revision ID: 0010
Revises: 0009
Add Column: rascunhos.obrigacao_id
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("rascunhos", sa.Column("obrigacao_id", UNIQUEIDENTIFIER(), nullable=True))
    op.create_foreign_key(
        "fk_rascunhos_obrigacao", "rascunhos", "obrigacoes", ["obrigacao_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("fk_rascunhos_obrigacao", "rascunhos", type_="foreignkey")
    op.drop_column("rascunhos", "obrigacao_id")