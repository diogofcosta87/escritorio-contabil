"""Endpoints de obrigacoes (contas a pagar/receber)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user

router = APIRouter()


@router.get("", tags=["obrigacoes"])
async def list_obrigacoes(payload: Annotated[dict, Depends(get_current_user)]):
    """Lista obrigacoes."""
    return {"obrigacoes": []}


@router.post("", tags=["obrigacoes"])
async def create_obrigacao(payload: Annotated[dict, Depends(get_current_user)]):
    """Cria obrigacao."""
    raise HTTPException(status_code=501, detail="Nao implementado")
