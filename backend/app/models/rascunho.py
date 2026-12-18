"""Rascunhos sujeitos a aprovacao humana (ex.: mensagens do agente Financeiro)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Rascunho(Base, TimestampMixin):
    """Rascunho gerado por agente, aguardando aprovacao/recusa humana."""

    __tablename__ = "rascunhos"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    tipo: Mapped[str] = mapped_column(String(30), nullable=False, server_default="mensagem")
    cobranca_id: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    obrigacao_id: Mapped[uuid.UUID | None] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("obrigacoes.id"), nullable=True, index=True
    )
    documento_id: Mapped[uuid.UUID | None] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("documentos.id"), nullable=True, index=True
    )
    cliente: Mapped[str] = mapped_column(String(255), nullable=False, server_default="")
    canal: Mapped[str | None] = mapped_column(String(30), nullable=True)
    degrau: Mapped[str | None] = mapped_column(String(30), nullable=True)
    texto: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, server_default="PENDENTE_APROVACAO")
    enviado: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    texto_ia: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    aprovado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    aprovado_por: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
