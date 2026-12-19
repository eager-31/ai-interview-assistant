from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str
    google_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    murf_api_key: str = ""
    assemblyai_api_key: str = ""
    jwt_secret: str = Field(min_length=32)
    jwt_expire_minutes: int = 60
    submit_answer_rate_limit: str = "10/minute"
    cors_origins: str = "http://localhost:5173"
    # Password reset emails. Without a key and a sender, /forgot-password answers 503.
    brevo_api_key: str = ""
    email_from: str = ""
    # Reset links are built from this, never from a request header, which a caller could forge.
    frontend_url: str = "http://localhost:5173"


settings = Settings()
