"""Extracao de campos por regras (regex), melhor esforço, sem IA.

Retorna um dict com os campos mais comuns (CNPJ, CPF, datas, emissor,
destinatario, vencimento, total, chave). Estrategia: rótulo -> valor na
mesma linha; se nao achar, tenta padroes globais. Nao e perfeito: variacao
de layout ou OCR ruim podem faltar/pegar errado. A IA (quando ativa) e mais
confiaveis; este caminho serve para documentos sem integracao de IA.
"""
import re

_LABEL = [
    (r'chave de acesso', 'chave'),
    (r'cnpj', 'cnpj'),
    (r'cpf', 'cpf'),
    (r'emitente|emissor|raz[ão]?\s*social|nome fantasia', 'emissor'),
    (r'destinat[áa]rio|cliente|benfeitor', 'destinatario'),
    (r'data de emiss[ãa]o|emiss[ãa]o', 'data_emissao'),
    (r'compet[êe]ncia', 'competencia'),
    (r'ven[cç]imento|data de vencimento|vencto', 'vencimento'),
    (r'total|valor total|s[ãa]o total|valor da nota|liquida[çc][ãa]o', 'total'),
]


def _first(pattern, text, flags=re.I):
    m = re.search(pattern, text, flags)
    return m.group(1).strip()[:300] if m else None


def extract_fields(text: str, tipo: str | None = None) -> dict:
    if not text or not text.strip():
        return {}
    norm = text.replace('\r\n', '\n').replace('\r', '\n')
    lines = [l.strip() for l in norm.split('\n') if l.strip()]
    campo: dict = {}

    def setv(key, value):
        value = (value or '').strip()
        if value and key not in campo:
            campo[key] = value[:300]

    # 1) rotulo -> valor na mesma linha
    for line in lines:
        for pat, key in _LABEL:
            m = re.match(r'(?:' + pat + r')\s*[:\-–]?\s*(.+)', line, re.I)
            if m:
                val = m.groups()[-1] if m.groups() else None
                if val and val.strip():
                    setv(key, val)
                    break

    # 2) padroes globais (quando o rotulo nao pegou)
    setv('cnpj', _first(r'\b(\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2})\b', norm))
    setv('cpf', _first(r'\b(\d{3}\.\d{3}\.\d{3}-\d{2})\b', norm))
    setv('data_emissao', _first(r'\b(\d{2}/\d{2}/\d{4})\b', norm))
    setv('total', _first(r'R\$\s?(\d{1,3}(?:\.\d{3})*(?:,\d{2})?)', norm))

    if tipo:
        campo.setdefault('tipo', tipo)
    return campo
