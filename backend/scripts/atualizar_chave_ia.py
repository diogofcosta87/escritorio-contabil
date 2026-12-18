#!/usr/bin/env python3
"""Atualiza a chave de IA (IntegracaoIA) sem expor a chave no chat.

Roda no seu PC, com a API no ar (ex.: http://localhost:8000).
Pede usuário/senha (login) e a NOVA chave (digitada oculta) e atualiza
a integração de IA do seu usuário. A chave nunca é impressa nem gravada aqui.

Uso:
    python atualizar_chave_ia.py
"""
import getpass
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "http://localhost:8000"


def request(method, base, path, payload=None, form=None, token=None):
    url = base.rstrip("/") + path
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
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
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
    base = input(f"URL da API [Enter={DEFAULT_BASE}]: ").strip() or DEFAULT_BASE

    username = input("Usuário (username): ").strip()
    password = getpass.getpass("Senha: ")

    print("\n1/2 logando...")
    status, res = request("POST", base, "/api/v1/auth/login",
                          form={"username": username, "password": password})
    if status != 200 or not isinstance(res, dict) or "access_token" not in res:
        print("Falha no login:", res)
        sys.exit(1)
    token = res["access_token"]
    print("   OK.")

    print("\n2/2 atualizando a integração de IA...")
    provider = input("Provider [gpt]: ").strip() or "gpt"
    base_url = input("Base URL (NVIDIA: https://integrate.api.nvidia.com/v1): ").strip() \
        or "https://integrate.api.nvidia.com/v1"
    model = input("Model (ex.: meta/llama-3.1-70b-instruct): ").strip()
    if not model:
        print("Model é obrigatório (o default não existe na NVIDIA).")
        sys.exit(1)
    api_key = getpass.getpass("Nova chave de IA (oculta): ").strip()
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
    status, res = request("POST", base, "/api/v1/integracoes", payload=payload, token=token)
    if status in (200, 201):
        print("\nOK. Integração atualizada.")
        if isinstance(res, dict):
            print("  provider:", res.get("provider"))
            print("  model:", res.get("model"))
            print("  base_url:", res.get("base_url"))
            print("  chave (mascarada):", res.get("api_key_masked"))
    else:
        print("\nFalha ao atualizar:", status, res)
        sys.exit(1)

    print("\nLembrete: a chave fica criptografada no banco. "
          "O worker/agentes rodando sozinhos precisam de uma integração de sistema (não do seu usuário).")


if __name__ == "__main__":
    main()
