"""Autenticacao, login e cadastro."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import select

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import AsyncSessionLocal
from app.models.usuario import Usuario

router = APIRouter()


class RegisterRequest(BaseModel):
    """Dados para cadastro de usuario."""

    username: str
    email: EmailStr
    password: str
    nome_completo: str

    @field_validator("password")
    @classmethod
    def senha_forte(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Senha deve ter no minimo 6 caracteres")
        return v


@router.post("/register", tags=["auth"], response_model=dict)
async def register(body: RegisterRequest):
    """Cadastra um novo usuario (perfil ATENDIMENTO, nao superuser).

    Desabilitado por padrão: criação de usuário é feita por superusuario/script.
    """
    if not getattr(settings, "allow_self_registration", False):
        raise HTTPException(status_code=403, detail="Cadastro publico desabilitado")
    async with AsyncSessionLocal() as session:
        resultado = await session.execute(select(Usuario).where(Usuario.username == body.username))
        if resultado.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Username ja existe")

        resultado = await session.execute(select(Usuario).where(Usuario.email == body.email))
        if resultado.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="Email ja cadastrado")

        user = Usuario(
            username=body.username,
            email=body.email,
            hashed_password=hash_password(body.password),
            nome_completo=body.nome_completo,
            perfil="ATENDIMENTO",
            ativo=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "superuser": False}
    )
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login", tags=["auth"])
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """Autentica usuario e retorna token."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Usuario).where(Usuario.username == form.username))
        user = result.scalar_one_or_none()

    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario ou senha invalidos",
        )
    if not user.ativo:
        raise HTTPException(status_code=403, detail="Usuario desativado")

    token = create_access_token(
        data={"sub": str(user.id), "username": user.username, "superuser": user.superuser}
    )
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", tags=["auth"])
async def me(payload: Annotated[dict, Depends(get_current_user)]):
    """Retorna dados do usuario autenticado."""
    return {"sub": payload.get("sub"), "username": payload.get("username")}