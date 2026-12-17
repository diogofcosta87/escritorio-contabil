"""Configurações da aplicação via variáveis de ambiente."""

from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações do sistema."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Aplicação
    app_name: str = "Escritório Contabil API"
    environment: str = "development"
    debug: bool = True

    # Segurança (defina no .env: SECRET_KEY)
    secret_key: str = ""
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    allow_self_registration: bool = False
    max_upload_mb: int = 10

    # Banco de dados (defina no .env: DATABASE_URL)
    database_url: str = ""
    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_server: str = "localhost"
    db_port: int = 1433
    db_name: str = "escritorio_contabil"
    db_user: str = "sa"
    db_password: str = ""
    db_trust_server_certificate: str = "yes"
    db_encrypt: str = "yes"

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    # Chroma
    chroma_host: str = "localhost"
    chroma_port: int = 8001

    # CORS
    cors_origins: list[str] = ["*"]

    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # LLM / IA
    openai_api_key: str = ""
    openai_base_url: str = ""
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Notificações
    whatsapp_api_url: str = ""
    whatsapp_token: str = ""

    # SMTP
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@escritorio.contabil"


settings = Settings()

# Segurança: recusa iniciar sem SECRET_KEY forte (token nao pode ser falsificado)
if (
    not settings.secret_key
    or len(settings.secret_key) < 32
    or settings.secret_key.strip().lower() in {"***", "changeme", "secret", "password", "changeme123"}
):
    raise RuntimeError("SECRET_KEY ausente ou fraca: defina uma chave forte (>=32 caracteres) no .env antes de iniciar.")

if not settings.database_url:
    password = quote_plus(settings.db_password)
    driver = quote_plus(settings.db_driver)
    settings.database_url = (
        f"mssql+aioodbc://{settings.db_user}:{password}"
        f"@{settings.db_server}:{settings.db_port}/{settings.db_name}"
        f"?driver={driver}"
        f"&TrustServerCertificate={settings.db_trust_server_certificate}"
        f"&Encrypt={settings.db_encrypt}"
    )