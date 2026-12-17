"""Helpers de data sem dependencias externas (testavel com stdlib)."""

import calendar
from datetime import date


def vencimento_do_mes(ano: int, mes: int, dia: int) -> date:
    """Vencimento no dia informado, ajustando para o fim do mes quando necessario."""
    ultimo_dia = calendar.monthrange(ano, mes)[1]
    return date(ano, mes, min(max(dia, 1), ultimo_dia))
