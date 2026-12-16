"""Schemas de entrada e saida da API (Pydantic)."""

from app.schemas.integracao_ia import IntegracaoCreate, IntegracaoResponse, IntegracaoUpdate
from app.schemas.obrigacao import ObrigacaoCreate, ObrigacaoResponse, ObrigacaoUpdate

__all__ = [
    "ObrigacaoCreate",
    "ObrigacaoResponse",
    "ObrigacaoUpdate",
    "IntegracaoCreate",
    "IntegracaoResponse",
    "IntegracaoUpdate",
]
