"""Modelo de log de tudo (eventos)."""

import uuid

from sqlalchemy import String, Text
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Evento(Base, TimestampMixin):
    """Trilha de auditoria: o que entrou, o que mudou, quem fez, quando."""

    __tablename__ = "eventos"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    tipo: Mapped[str] = mapped_column(String(50), nullable=False)
    entidade: Mapped[str] = mapped_column(String(50), nullable=False)
    entidade_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    acao: Mapped[str] = mapped_column(String(100), nullable=False)
    detalhe: Mapped[str | None] = mapped_column(Text, nullable=True)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)
