"""rascunhos para aprovacao

Revision ID: 0008
Revises: 0007
Create Table: rascunhos
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rascunhos",
        sa.Column("id", mssql.UNIQUEIDENTIFIER(), primary_key=True),
        sa.Column("tipo", sa.String(30), nullable=False, server_default="mensagem"),
        sa.Column("cobranca_id", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("cliente", sa.String(255), nullable=False, server_default=""),
        sa.Column("canal", sa.String(30), nullable=True),
        sa.Column("degrau", sa.String(30), nullable=True),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="PENDENTE_APROVACAO"),
        sa.Column("enviado", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("aprovado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("aprovado_por", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_by", mssql.UNIQUEIDENTIFIER(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("GETDATE()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("GETDATE()"), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("rascunhos")
