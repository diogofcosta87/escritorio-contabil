"""Configurações da aplicação via variáveis de ambiente."""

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

    # Banco de dados (defina no .env: DATABASE_URL)
    database_url: str = ""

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