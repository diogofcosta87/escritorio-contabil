"""rascunho -> documento (link para o agente Atendimento)

Revision ID: 0012
Revises: 0011
Add Column: rascunhos.documento_id
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("rascunhos", sa.Column("documento_id", UNIQUEIDENTIFIER(), nullable=True))
    op.create_foreign_key(
        "fk_rascunhos_documento", "rascunhos", "documentos", ["documento_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("fk_rascunhos_documento", "rascunhos", type_="foreignkey")
    op.drop_column("rascunhos", "documento_id")