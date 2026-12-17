"""Escritorio Contabil API - FastAPI application."""

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import auth, clientes, cobrancas, integracoes, obrigacoes, documentos, pagamentos, rascunhos
from app.core.config import settings
from app.db.session import check_database_connection

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando API...")
    logger.info("API %s iniciada", settings.app_name)
    yield
    logger.info("Finalizando API...")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API de gestao de escritorio contabil",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["root"])
async def root():
    return {"message": settings.app_name, "version": "0.1.0", "status": "ok"}


@app.get("/health", tags=["health"])
async def health():
    """Health check basico."""
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health/db", tags=["health"])
async def health_db():
    """Health check com verificar banco."""
    try:
        await check_database_connection()
        return {"status": "ok", "database": "connected"}
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "error", "database": str(exc)})


# Rotas v1
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(clientes.router, prefix="/api/v1/clientes", tags=["clientes"])
app.include_router(obrigacoes.router, prefix="/api/v1/obrigacoes", tags=["obrigacoes"])
app.include_router(documentos.router, prefix="/api/v1/documentos", tags=["documentos"])
app.include_router(integracoes.router, prefix="/api/v1/integracoes", tags=["integracoes"])
app.include_router(cobrancas.router, prefix="/api/v1/cobrancas", tags=["financeiro"])
app.include_router(pagamentos.router, prefix="/api/v1/pagamentos", tags=["financeiro"])
app.include_router(rascunhos.router, prefix="/api/v1/rascunhos", tags=["aprovacoes"])