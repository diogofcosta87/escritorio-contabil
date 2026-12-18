"""Modelo de integracao de IA por usuario (escritorio)."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class IntegracaoIA(Base, TimestampMixin):
    """Credencial de IA cadastrada pelo proprio usuario (claude/gpt/gemini)."""

    __tablename__ = "integracoes_ia"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(20), nullable=False)
    api_key_enc: Mapped[str] = mapped_column(String(1000), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    model: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="1")
    is_global: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    aceite_termos: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    aceite_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    aceite_por: Mapped[uuid.UUID | None] = mapped_column(UNIQUEIDENTIFIER(), nullable=True)