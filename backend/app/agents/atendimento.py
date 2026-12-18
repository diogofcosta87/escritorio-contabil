"""Agente Atendimento (setor ATENDIMENTO).

Regras programadas: vencimentos de solicitações/respostas ao cliente (régua por dias).
IA so onde ha linguagem; mensagem e RASCUNHO de modelo aprovado, aprovacao
humana obrigatoria; NUNCA envia automaticamente.
"""
from app.agents.base import montar

SETOR = "ATENDIMENTO"
NOME = "Atendimento"

TEMPLATE = (
    "Olá {cliente}, sobre {descricao}.\n"
    "Situação: {degrau}\n"
    "Vencimento: {vencimento}\n"
    "Valor: R$ {valor}\n"
    "Retornamos para dar andamento. Se já foi respondido, desconsidere."
)


def rascunho_obrigacao(*, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    return montar(template=TEMPLATE, cliente=cliente, valor=valor, vencimento=vencimento, dias=dias, descricao=descricao)