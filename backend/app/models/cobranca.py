"""Modelo de contas a receber (cobrancas/honorarios) - Financeiro."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Cobranca(Base, TimestampMixin):
    """Conta a receber (ex.: honorario do cliente)."""

    __tablename__ = "cobrancas"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    cliente_id: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False
    )
    descricao: Mapped[str] = mapped_column(String(500), nullable=False)
    valor: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, server_default="0")
    data_vencimento: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="PENDENTE")
    data_pagamento: Mapped[date | None] = mapped_column(Date, nullable=True)
    canal: Mapped[str | None] = mapped_column(String(20), nullable=True)
    observacoes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)