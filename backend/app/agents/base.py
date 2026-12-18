"""Base compartilhada dos agentes: regras determinísticas + template aprovado.

Nunca envia: retorna rascunho PENDENTE_APROVACAO para aprovação humana.
"""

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


def montar(*, template: str, cliente: str, valor: float, vencimento: str, dias: int, descricao: str = "") -> dict:
    degrau = degrau_para(dias)
    texto = template.format(
        cliente=cliente, valor=_br(valor), vencimento=vencimento, degrau=degrau, descricao=descricao
    )
    return {
        "status": "PENDENTE_APROVACAO",
        "canal": "whatsapp/email",
        "degrau": degrau,
        "texto": texto,
        "enviado": False,
    }