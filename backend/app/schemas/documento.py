"""Schemas de documento (Pydantic)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentoResponse(BaseModel):
    id: UUID
    cliente_id: UUID
    cliente_nome: str | None = None
    tipo: str | None = None
    arquivo_original: str | None = None
    mime: str | None = None
    tamanho: int = 0
    status: str
    ia_status: str | None = None
    ia_erro: str | None = None
    texto_extraido: str | None = None
    dados_estruturados: str | None = None
    campos: str | None = None
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)