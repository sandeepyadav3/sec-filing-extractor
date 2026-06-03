from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "segmental"
    max_upload_mb: int = 25
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    max_llm_chars: int = 1_500_000
    max_periods: int = 10

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


settings = Settings()
