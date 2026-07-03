from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    database_url: str = "sqlite+aiosqlite:///./aramex.db"
    supabase_url: str | None = None
    supabase_key: str | None = None
    supabase_storage_bucket: str = "pdfs"
    local_storage_path: str = "./uploads"
    cors_origins: str = "http://localhost:5173"


settings = Settings()
