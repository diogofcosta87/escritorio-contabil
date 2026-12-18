"""Agentes de negocio (especialistas). Um modulo por area."""

from app.agents import atendimento, contabil, dp, fiscal, gestao

# setor_responsavel (Obrigacao) -> modulo do agente
AGENTES_OBRIGACAO = {
    dp.SETOR: dp,
    fiscal.SETOR: fiscal,
    contabil.SETOR: contabil,
    gestao.SETOR: gestao,
    atendimento.SETOR: atendimento,
}