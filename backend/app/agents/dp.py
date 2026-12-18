"""Agente Departamento Pessoal (setor DP).

Regras programadas: vencimentos de encargos/folha/eSocial (régua por dias).
IA so onde ha linguagem; mensagem e RASCUNHO de modelo aprovado, aprovacao
humana obrigatoria; NUNCA envia automaticamente.
"""
from app.agents.base import montar

SETOR = "DP"
NOME = "Departamento Pessoal"

TEMPLATE = (
    "Olá {cliente}, referente a {descricao}.\n"
    "Situação: {degrau}\n"
    "Vencimento: {vencimento}\n"
    "Valor: R$ {valor}\n"
    "Se a pendência já foi tratada, desconsidere esta mensagem."
)


def rascunho_obrigacao(*, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    return montar(template=TEMPLATE, cliente=cliente, valor=valor, vencimento=vencimento, dias=dias, descricao=descricao)