from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    port: int = 8000
    node_env: str = "development"
    database_url: str = "sqlite+aiosqlite:///./careerpilot.db"
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "careerpilot_knowledge"
    jwt_secret: str = "dev-secret-change-me-in-production-32b"
    jwt_expire_seconds: int = 86400
    google_genai_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "text-embedding-004"
    use_local_embeddings: bool = False

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:5174",
        "https://career-pilot-ai-pi-nine.vercel.app",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
