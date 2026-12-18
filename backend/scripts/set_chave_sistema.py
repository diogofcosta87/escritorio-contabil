#!/usr/bin/env python3
"""Define a INTEGRACAO GLOBAL (sistema/oficina) de IA com a chave NVIDIA.

Roda no PC, com a API no ar (http://localhost:8000). Pede usuario/senha do ADMIN
(ocultos) e a chave NVIDIA (oculta), seleciona o MELHOR modelo automaticamente
(via GET /v1/models) e faz PUT /api/v1/integracoes/sistema.
A chave nunca e impressa nem gravada no chat.
"""
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://localhost:8000"

# Modelos fortes para tarefas gerais/agente, em ordem de preferencia.
# Se um nao estiver disponivel no endpoint, o script usa o proximo da lista.
PREFERRED_MODELS = [
    "meta/llama-3.3-70b-instruct",
    "nvidia/llama-3.3-nemotron-super-49b-v1.5",
    "openai/gpt-oss-120b",
    "nvidia/llama-3.1-nemotron-ultra-253b-v1",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "meta/llama-3.1-70b-instruct",
]
DEFAULT_MODEL = "meta/llama-3.3-70b-instruct"

# Trechos que indicam modelo NAO-conversador (embed/parse/etc) -> fora da escolha.
NON_CHAT = ("embed", "embedder", "parse", "rerank", "speech", "tts", "whisper",
            "image", "vision", "diffusion", "edit", "segment", "upscal",
            "classif", "reward", "guard", "safety", "nemoguard")


def request(method, path, payload=None, form=None, token=None):
    data = None
    headers = {"Accept": "application/json"}
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    elif payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode()
            return r.status, json.loads(body) if body else None
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="ignore")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body


def fetch_model_ids(api_key, base_url):
    """Lista os ids de modelos do provider (GET {base_url}/models)."""
    url = base_url.rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}",
    })
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode())
    return [m.get("id") for m in data.get("data", []) if m.get("id")]


def pick_best_model(api_key, base_url):
    """Devolve (modelo, como). Escolhe o melhor disponivel; fallback para o default."""
    try:
        ids = fetch_model_ids(api_key, base_url)
    except Exception as e:
        return DEFAULT_MODEL, f"nao consegui listar ({type(e).__name__}); usei o default"
    chat = [i for i in ids if not any(k in i.lower() for k in NON_CHAT)]
    for p in PREFERRED_MODELS:
        if p in chat:
            return p, "escolhido da lista NVIDIA (preferencia)"
    if chat:
        return chat[0], "primeiro modelo de chat na lista NVIDIA"
    return DEFAULT_MODEL, "lista sem modelo de chat; usei o default"


def main():
    username = input("Usuário admin: ").strip()
    password = getpass.getpass("Senha admin: ")

    print("\n1/2 logando como admin...")
    status, res = request("POST", "/api/v1/auth/login",
                          form={"username": username, "password": password})
    if status != 200 or not isinstance(res, dict) or "access_token" not in res:
        print("Falha no login do admin:", res)
        sys.exit(1)
    token = res["access_token"]
    print("   OK.")

    print("\n2/2 definindo a integracao GLOBAL (sistema)...")
    provider = input("Provider [gpt]: ").strip() or "gpt"
    base_url = input("Base URL (NVIDIA: https://integrate.api.nvidia.com/v1): ").strip() \
        or "https://integrate.api.nvidia.com/v1"
    api_key = getpass.getpass("Nova chave NVIDIA (oculta): ").strip()
    if not api_key:
        print("Chave vazia.")
        sys.exit(1)

    print("\nSelecionando o melhor modelo automaticamente...")
    model, how = pick_best_model(api_key, base_url)
    print(f"  modelo escolhido: {model}")
    print(f"  como: {how}")

    payload = {
        "provider": provider,
        "api_key": api_key,
        "model": model,
        "base_url": base_url,
        "aceite_termos": True,
    }
    status, res = request("PUT", "/api/v1/integracoes/sistema", payload=payload, token=token)
    if status in (200, 201):
        print("\nOK. Integracao GLOBAL definida (usada por todos os agentes).")
        if isinstance(res, dict):
            print("  provider:", res.get("provider"))
            print("  model:", res.get("model"))
            print("  base_url:", res.get("base_url"))
            print("  chave (mascarada):", res.get("api_key_masked"))
    else:
        print("\nFalha:", status, res)
        sys.exit(1)


if __name__ == "__main__":
    main()