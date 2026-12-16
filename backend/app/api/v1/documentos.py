"""Endpoints de documentos e IA."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_current_user

router = APIRouter()


@router.get("", tags=["documentos"])
async def list_documentos(payload: Annotated[dict, Depends(get_current_user)]):
    """Lista documentos."""
    return {"documentos": []}


@router.post("", tags=["documentos"])
async def upload_documento(payload: Annotated[dict, Depends(get_current_user)]):
    """Upload de documento com processamento IA."""
    raise HTTPException(status_code=501, detail="Nao implementado")
