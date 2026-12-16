# Dockerfile para backend FastAPI + Celery + IA
# Multi-stage build para imagem final menor

# ---- Base stage ----
FROM python:3.11-slim as base

# Variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Instala dependências do sistema (ODBC, OCR, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    # ODBC Driver para SQL Server
    curl gnupg2 apt-transport-https \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    # OCR dependencies (Debian 13/trixie package names)
    libgl1 libglib2.0-0 libsm6 libxext6 libxrender-dev libgomp1 \
    # Build tools para algumas libs Python
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Diretório de trabalho
WORKDIR /app

# Copia apenas arquivos de dependência primeiro (cache layer)
COPY pyproject.toml ./

# Instala dependências Python
RUN pip install --upgrade pip && \
    pip install -e ".[dev]"

# ---- Development stage ----
FROM base as development

# Copia código fonte
COPY . .

# Cria usuário não-root
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expõe porta
EXPOSE 8000

# Comando padrão (sobrescrito no docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ---- Production stage ----
FROM base as production

# Copia código fonte
COPY . .

# Compila bytecode
RUN python -m compileall -q /app

# Cria usuário não-root
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expõe porta
EXPOSE 8000

# Comando produção (Gunicorn + Uvicorn workers)
CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "--access-logfile", "-", "--error-logfile", "-"]