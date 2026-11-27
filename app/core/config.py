from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "RAG UNED API"
    VERSION: str = "1.0.0"

    # Seguridad y CORS
    # Sin valor por defecto: obliga a definirla en .env para arrancar
    API_SECRET_KEY: str
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]

    # Límites de ingesta de documentos
    MAX_FILE_SIZE_MB: int = 10
    UPLOAD_DIR: str = "uploads/pdfs"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()