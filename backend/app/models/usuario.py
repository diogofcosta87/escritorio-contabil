"""Modelo de Usuario."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Usuario(Base, TimestampMixin):
    """Usuario do sistema."""

    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(UNIQUEIDENTIFIER(), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    nome_completo: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[str] = mapped_column(String(20), nullable=False, server_default="ATENDIMENTO", index=True)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="1", index=True)
    superuser: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
    ultimo_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, server_default="America/Sao_Paulo")
    notificacoes_email: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="1")
    notificacoes_whatsapp: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="0")
