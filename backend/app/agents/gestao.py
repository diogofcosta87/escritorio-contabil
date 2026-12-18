"""Agente Gestão (setor GESTAO).

Regras programadas: vencimentos de tarefas/revisões/KPIs (régua por dias).
IA so onde ha linguagem; mensagem e RASCUNHO de modelo aprovado, aprovacao
humana obrigatoria; NUNCA envia automaticamente.
"""
from app.agents.base import montar

SETOR = "GESTAO"
NOME = "Gestão"

TEMPLATE = (
    "Olá {cliente}, referente a {descricao}.\n"
    "Situação: {degrau}\n"
    "Vencimento: {vencimento}\n"
    "Valor: R$ {valor}\n"
    "Acompanhe e conclua antes do prazo. Se já foi resolvido, desconsidere."
)


def rascunho_obrigacao(*, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    return montar(template=TEMPLATE, cliente=cliente, valor=valor, vencimento=vencimento, dias=dias, descricao=descricao)