"""Validacao/extracao com IA (claude/gpt/gemini) usando a integracao do usuario."""

import json
import re

import httpx

from app.core.crypto import decrypt

PROMPT = (
    "Você é um extrator fiscal. Leia o texto do documento e retorne APENAS um objeto JSON "
    "com os campos que conseguir identificar (ex.: tipo, emissor, cnpj, numero, data_emissao, valor, "
    "descricao, vencimento). Não invente; use null quando não souber. Retorne somente o JSON, sem markdown."
)


def _extract_json(text: str):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def extract_with_ia(integracao, texto: str):
    """Retorna (dados_dict|None, erro|None)."""
    try:
        key = decrypt(integracao.api_key_enc)
    except Exception as e:
        return None, f"Falha ao decifrar chave: {e}"
    provider = (integracao.provider or "").lower()
    model = integracao.model or None
    base = (integracao.base_url or "").strip()
    url = headers = payload = None

    if provider == "gpt":
        url = (base.rstrip("/") + "/chat/completions") if base else "https://api.openai.com/v1/chat/completions"
        model = model or "gpt-4o-mini"
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        payload = {"model": model, "temperature": 0, "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": "Documento:\n\n" + texto[:20000]}]}
    elif provider == "claude":
        url = "https://api.anthropic.com/v1/messages"
        model = model or "claude-3-5-sonnet-latest"
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        payload = {"model": model, "max_tokens": 1024, "messages": [
            {"role": "user", "content": PROMPT + "\n\nDocumento:\n\n" + texto[:20000]}]}
    elif provider == "gemini":
        model = model or "gemini-2.5-flash"
        url = (base.rstrip("/") + "/models/" + model + ":generateContent") if base else (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent")
        url += ("&" if "?" in url else "?") + "key=" + key
        headers = {"content-type": "application/json"}
        payload = {"contents": [{"role": "user", "parts": [{"text": PROMPT + "\n\nDocumento:\n\n" + texto[:20000]}]}]}
    else:
        return None, f"Provider não suportado: {provider}"

    try:
        with httpx.Client(timeout=60) as client:
            r = client.post(url, headers=headers, json=payload)
        if r.status_code >= 400:
            return None, f"IA respondeu {r.status_code}: {r.text[:200]}"
        data = r.json()
        if provider == "claude":
            txt = "".join(c.get("text", "") for c in data.get("content", []) if isinstance(c, dict))
        elif provider == "gemini":
            txt = ""
            for part in ((data.get("candidates") or [{}])[0].get("content", {}).get("parts", []) or []):
                txt += part.get("text", "")
        else:
            txt = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        dados = _extract_json(txt)
        if dados is None:
            return None, "Resposta da IA não é JSON válido"
        return dados, None
    except Exception as e:
        return None, f"Erro ao chamar IA: {e}"