"""Criptografia simetrica para guardar chaves de API (Fernet).

A chave de cripto e derivada de SECRET_KEY. Em production, use uma chave
dedicada (env AI_ENCRYPTION_KEY) e gerenciada por secret manager.
"""

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

_DEV_KEY = "dev-only-do-not-use-in-production-change-me-32b!!"


def _fernet() -> Fernet:
    secret = settings.secret_key or os.environ.get("AI_ENCRYPTION_KEY") or _DEV_KEY
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())
    return Fernet(key)


def encrypt(plain: str) -> str:
    return _fernet().encrypt(plain.encode()).decode()


def decrypt(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        raise ValueError("Falha ao decifrar a chave de API")