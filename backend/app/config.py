from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    app_name: str = "AlphaForge"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+asyncpg://alphaforge:alphaforge@localhost:5432/alphaforge"
    redis_url: str = "redis://localhost:6379/0"

    groww_api_base_url: str = "https://api.groww.in"
    groww_api_key: SecretStr = SecretStr("")
    groww_api_secret: SecretStr = SecretStr("")
    groww_access_token: SecretStr = SecretStr("")
    groww_enable_live_trading: bool = False

    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = ""
    news_sentiment_enabled: bool = False

    max_stock_weight: float = Field(default=0.10, gt=0, le=1)
    max_sector_weight: float = Field(default=0.25, gt=0, le=1)
    max_portfolio_var: float = Field(default=0.05, gt=0, le=1)
    target_annual_volatility: float = Field(default=0.15, gt=0, le=1)
    monthly_sip_inr: float = Field(default=40_000, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
