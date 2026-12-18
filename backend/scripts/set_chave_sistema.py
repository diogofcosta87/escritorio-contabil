#!/usr/bin/env python3
"""Define a INTEGRACAO GLOBAL (sistema/oficina) de IA com a chave NVIDIA.

Roda no PC, com a API no ar (http://localhost:8000). Pede usuario/senha do ADMIN
(ocultos) e a chave NVIDIA (oculta) e faz PUT /api/v1/integracoes/sistema.
A chave nunca e impressa nem gravada no chat.
"""
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://localhost:8000"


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
    model = input("Model (ex.: meta/llama-3.1-70b-instruct): ").strip()
    if not model:
        print("Model e obrigatorio.")
        sys.exit(1)
    api_key = getpass.getpass("Nova chave NVIDIA (oculta): ").strip()
    if not api_key:
        print("Chave vazia.")
        sys.exit(1)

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
