"""Extracao de campos por regras: replica os campos que EXISTEM no documento
(rotulo e valor como estao no texto), sem inventar/normalizar campos novos.
Melhor esforco (depende do layout). Com IA ativa, a IA faz a extracao
estruturada (dados_estruturados). Este caminho e para o sem IA.
"""
import re

_KEYWORDS = (r'chave de acesso|cnpj|cpf|emitente|emissor|raz[ãa]o social|'
             r'nome fantasia|destinat[áa]rio|cliente|benfeitor|data de emiss[ãa]o|'
             r'emiss[ãa]o|compet[êe]ncia|ven[cç]imento|data de vencimento|vencto|'
             r'total|valor total|valor da nota|s[ãa]o total|liquida[çc][ãa]o|'
             r'item|quantidade|descri[çc][ãa]o|valor unit[áa]rio')


def extract_fields(text: str, tipo: str | None = None) -> dict:
    if not text or not text.strip():
        return {}
    norm = text.replace('\r\n', '\n').replace('\r', '\n')
    lines = [l.strip() for l in norm.split('\n') if l.strip()]
    campo: dict = {}

    def add(label, valor):
        label = (label or '').strip(' :–-')
        valor = (valor or '').strip()
        if not label or not valor or len(label) > 80:
            return
        if not re.search(r'[A-Za-zÀ-ÿ]', label):
            return
        key = re.sub(r'\s+', ' ', label).strip()
        if any(k.lower() == key.lower() for k in campo):
            return
        campo[key] = valor[:300]

    for line in lines:
        # 1) "Rotulo: valor" ou "Rotulo – valor" (rotulo como no documento)
        m = re.match(r'^(?P<label>[^:]{1,80}?)\s*[:–]\s*(?P<valor>.+?)\s*$', line)
        if m and m.group('valor').strip():
            add(m.group('label'), m.group('valor'))
            continue
        # 2) palavra-chave do documento + valor, sem dois-pontos
        m = re.match(r'^(?P<label>' + _KEYWORDS + r'\.?)\b\s*[:–\-]?\s*(?P<valor>.+?)\s*$', line, re.I)
        if m and m.group('valor').strip():
            add(m.group('label'), m.group('valor'))
    return campo
