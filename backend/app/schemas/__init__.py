"""Schemas de entrada e saida da API (Pydantic)."""

from app.schemas.documento import DocumentoResponse
from app.schemas.pagamento import PagamentoCreate, PagamentoResponse, PagamentoUpdate
from app.schemas.cobranca import CobrancaCreate, CobrancaResponse, CobrancaUpdate, EventoResponse
from app.schemas.integracao_ia import IntegracaoCreate, IntegracaoResponse, IntegracaoUpdate
from app.schemas.obrigacao import ObrigacaoCreate, ObrigacaoResponse, ObrigacaoUpdate

__all__ = [
    "ObrigacaoCreate",
    "ObrigacaoResponse",
    "ObrigacaoUpdate",
    "CobrancaCreate",
    "CobrancaResponse",
    "CobrancaUpdate",
    "EventoResponse",
    "PagamentoCreate",
    "PagamentoResponse",
    "PagamentoUpdate",
    "DocumentoResponse",
    "IntegracaoCreate",
    "IntegracaoResponse",
    "IntegracaoUpdate",
]
