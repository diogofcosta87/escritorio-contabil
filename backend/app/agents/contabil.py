"""Agente Contábil (setor CONTABIL).

Regras programadas: vencimentos de lançamentos/fechamento/conciliação (régua por dias).
IA so onde ha linguagem; mensagem e RASCUNHO de modelo aprovado, aprovacao
humana obrigatoria; NUNCA envia automaticamente.
"""
from app.agents.base import montar

SETOR = "CONTABIL"
NOME = "Contábil"

TEMPLATE = (
    "Olá {cliente}, referente a {descricao}.\n"
    "Situação contábil: {degrau}\n"
    "Vencimento: {vencimento}\n"
    "Valor: R$ {valor}\n"
    "Nasci a confirmar/processar antes do prazo. Se já foi feito, desconsidere."
)


def rascunho_obrigacao(*, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    return montar(template=TEMPLATE, cliente=cliente, valor=valor, vencimento=vencimento, dias=dias, descricao=descricao)