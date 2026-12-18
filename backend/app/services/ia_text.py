"""IA para linguagem: redige/adapta o texto do rascunho.

Fatos (valor, vencimento, situação/degrau, referência) são FIXOS e vêm da regra;
a IA só ajusta a linguagem/clareza. Nunca altera números/datas. Retorna None
se a IA não estiver disponível/falhar (o chamador usa o template aprovado).
"""
import httpx

from app.core.crypto import decrypt

SISTEMA = (
    "Você reescreve uma mensagem de cobrança/pendência para um cliente. "
    "Mantenha EXATAMENTE os fatos fornecidos (valor, vencimento, situação/degrau, "
    "referência) — não altere números, datas nem valores. Ajuste apenas a linguagem/"
    "clareza, tom profissional e breve. Retorne SOMENTE o texto da mensagem, "
    "sem Markdown, sem aspas, sem explicações."
)


def _call(integracao, user_content: str) -> str | None:
    try:
        key = decrypt(integracao.api_key_enc)
    except Exception:
        return None
    provider = (integracao.provider or "").lower()
    model = integracao.model or None
    base = (integracao.base_url or "").strip()
    url = headers = payload = None

    if provider == "gpt":
        url = (base.rstrip("/") + "/chat/completions") if base else "https://api.openai.com/v1/chat/completions"
        model = model or "gpt-4o-mini"
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        payload = {"model": model, "temperature": 0.2, "max_tokens": 800, "messages": [
            {"role": "system", "content": SISTEMA}, {"role": "user", "content": user_content}]}
    elif provider == "claude":
        url = "https://api.anthropic.com/v1/messages"
        model = model or "claude-3-5-sonnet-latest"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        payload = {"model": model, "max_tokens": 800, "messages": [{"role": "user", "content": user_content}]}
    elif provider == "gemini":
        model = model or "gemini-3.6-flash"
        url = (base.rstrip("/") + "/models/" + model + ":generateContent") if base else (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent")
        url += ("&" if "?" in url else "?") + "key=" + key
        headers = {"content-type": "application/json"}
        payload = {"contents": [{"role": "user", "parts": [{"text": user_content}]}]}
    else:
        return None

    try:
        with httpx.Client(timeout=60) as client:
            r = client.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            return None
        data = r.json()
        if provider == "claude":
            return "".join(c.get("text", "") for c in data.get("content", []) if isinstance(c, dict)).strip() or None
        if provider == "gemini":
            return "".join(p.get("text", "") for p in ((data.get("candidates") or [{}])[0].get("content", {}).get("parts", []) or [])).strip() or None
        return ((data.get("choices") or [{}])[0].get("message", {}).get("content", "") or "").strip() or None
    except Exception:
        return None


def gerar_texto(integracao, *, cliente, valor: float, vencimento, degrau, descricao, base_texto: str) -> str | None:
    """Gera o texto da mensagem via IA (só linguagem; fatos do contexto são fixos)."""
    user = (
        f"Fatos (fixos, não altere):\n"
        f"- Cliente: {cliente}\n"
        f"- Valor: R$ {valor:,.2f}\n"
        f"- Vencimento: {vencimento}\n"
        f"- Situação: {degrau}\n"
        f"- Referência: {descricao}\n\n"
        f"Mensagem-base (estilo aprovado):\n{base_texto}\n\n"
        "Reescreva a mensagem mantendo os fatos acima."
    )
    txt = _call(integracao, user)
    if not txt:
        return None
    txt = txt.strip()
    if txt.startswith("```"):
        lines = [l for l in txt.splitlines() if not l.strip().startswith("```")]
        txt = "\n".join(lines).strip()
    return txt or None