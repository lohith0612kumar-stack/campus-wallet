"""Application configuration settings."""

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime settings for the FastAPI application."""

    database_url: str = "postgresql+psycopg://wallet:wallet@localhost:5432/campus_wallet"
    allowed_timestamp_skew_seconds: int = 300
    offline_spend_limit_paise: int = 20_000

    model_config = ConfigDict(env_prefix="WALLET_", extra="ignore")


settings = Settings()
