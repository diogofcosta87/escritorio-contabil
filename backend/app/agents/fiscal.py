"""Agente Fiscal (setor FISCAL).

Regras programadas: vencimentos de tributos/DAS/declarações (régua por dias).
IA so onde ha linguagem; mensagem e RASCUNHO de modelo aprovado, aprovacao
humana obrigatoria (efeito fiscal); NUNCA envia automaticamente.
"""
from app.agents.base import montar

SETOR = "FISCAL"
NOME = "Fiscal"

TEMPLATE = (
    "Olá {cliente}, referente a {descricao}.\n"
    "Situação fiscal: {degrau}\n"
    "Vencimento: {vencimento}\n"
    "Valor: R$ {valor}\n"
    "Confirme a regularização antes do prazo. Se já efetuou, desconsidere."
)


def rascunho_obrigacao(*, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    return montar(template=TEMPLATE, cliente=cliente, valor=valor, vencimento=vencimento, dias=dias, descricao=descricao)