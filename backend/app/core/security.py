"""Seguranca - hash de senhas e tokens JWT."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = settings.secret_key or "***"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


def hash_password(password: str) -> str:
    """Gera hash bcrypt da senha."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha confere com o hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str | None = None, data: dict[str, Any] | None = None, expires_delta: timedelta | None = None) -> str:
    """Cria token JWT de acesso."""
    to_encode: dict[str, Any] = data.copy() if data else {}
    if subject:
        to_encode["sub"] = str(subject)
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    """Decodifica token JWT."""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])