"""Agente Financeiro (especialista).

Regras programadas: geracao mensal de honorarios e regua D+1/D+5/D+10.
IA so onde ha linguagem (ler boleto, classificar, rascunhar mensagem).
Mensagens sao RASCUNHAS de modelo aprovado e exigem aprovacao humana;
NUNCA enviam automaticamente. Efeito fiscal/legal: prepara, humano aprova.
"""

TEMPLATE_COBRANCA = (
    "Olá {cliente}, segue o resumo dos honorários do escritório.\n"
    "Valor: R$ {valor}\n"
    "Vencimento: {vencimento}\n"
    "Situação: {degrau}\n"
    "Se você já efetuou o pagamento, desconsidere esta mensagem."
)


def _br(valor: float) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def degrau_para(dias: int) -> str:
    if dias < 0:
        if dias <= -10:
            return "Atrasado D+10"
        if dias <= -5:
            return "Atrasado D+5"
        return "Atrasado D+1"
    if dias == 0:
        return "Vence hoje"
    if dias <= 3:
        return "Revisa D-3"
    if dias <= 7:
        return "Revisa D-7"
    return "Revisa D-30"


def rascunho_cobranca(*, cliente: str, valor: float, vencimento: str, dias: int) -> dict:
    """Monta um RASCUNHO de cobrança a partir de modelo aprovado.

    Nao envia: retorna PENDENTE_APROVACAO para aprovação humana.
    """
    degrau = degrau_para(dias)
    texto = TEMPLATE_COBRANCA.format(
        cliente=cliente, valor=_br(valor), vencimento=vencimento, degrau=degrau
    )
    return {
        "status": "PENDENTE_APROVACAO",
        "canal": "whatsapp/email",
        "degrau": degrau,
        "texto": texto,
        "enviado": False,
    }
