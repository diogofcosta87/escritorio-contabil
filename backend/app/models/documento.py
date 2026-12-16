"""Modelo de documento (upload + extracao + validacao opcional com IA)."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Documento(Base, TimestampMixin):
    """Documento enviado pelo cliente."""

    __tablename__ = "documentos"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    cliente_id: Mapped[uuid.UUID] = mapped_column(
        UNIQUEIDENTIFIER(), ForeignKey("clientes.id", ondelete="CASCADE"), nullable=False
    )
    tipo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    arquivo_original: Mapped[str] = mapped_column(String(500), nullable=False)
    arquivo_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tamanho: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    texto_extraido: Mapped[str | None] = mapped_column(Text, nullable=True)
    dados_estruturados: Mapped[str | None] = mapped_column(Text, nullable=True)
    campos: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="RECEBIDO")
    ia_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    ia_erro: Mapped[str | None] = mapped_column(Text, nullable=True)
    integracao_id: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), ForeignKey("integracoes_ia.id", ondelete="SET NULL"), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)