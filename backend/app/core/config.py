from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(default="Sentinel FX", alias="APP_NAME")
    app_env: Literal["development", "staging", "production"] = Field(
        default="development", alias="APP_ENV"
    )
    app_debug: bool = Field(default=True, alias="APP_DEBUG")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    frontend_origins: list[str] = Field(default=["http://localhost:5173"], alias="FRONTEND_ORIGINS")
    database_url: str = Field(default="sqlite+aiosqlite:///./sentinel_fx.db", alias="DATABASE_URL")
    secret_key: str = Field(alias="SECRET_KEY")
    encryption_key: str = Field(alias="ENCRYPTION_KEY")
    operator_api_key: str | None = Field(default=None, alias="OPERATOR_API_KEY")
    telegram_bot_token: str | None = Field(default=None, alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str | None = Field(default=None, alias="TELEGRAM_CHAT_ID")
    mt5_login: int | None = Field(default=None, alias="MT5_LOGIN")
    mt5_password: str | None = Field(default=None, alias="MT5_PASSWORD")
    mt5_server: str | None = Field(default=None, alias="MT5_SERVER")
    mt5_path: str | None = Field(default=None, alias="MT5_PATH")
    mt5_timeout: int = Field(default=10000, alias="MT5_TIMEOUT")
    default_symbol: str = Field(default="EURUSD", alias="DEFAULT_SYMBOL")
    default_symbols: list[str] = Field(
        default=[
            "EURUSD",
            "GBPUSD",
            "USDJPY",
            "USDCHF",
            "USDCAD",
            "AUDUSD",
            "NZDUSD",
            "EURJPY",
            "GBPJPY",
            "EURGBP",
            "EURAUD",
            "XAUUSD",
        ],
        alias="DEFAULT_SYMBOLS",
    )
    default_timeframes: list[str] = Field(default=["M1", "M5", "M15", "H1", "H4"], alias="DEFAULT_TIMEFRAMES")
    max_open_trades: int = Field(default=5, alias="MAX_OPEN_TRADES")
    max_daily_loss_pct: float = Field(default=3.0, alias="MAX_DAILY_LOSS_PCT")
    max_drawdown_pct: float = Field(default=10.0, alias="MAX_DRAWDOWN_PCT")
    risk_per_trade_pct: float = Field(default=1.0, alias="RISK_PER_TRADE_PCT")
    min_signal_quality: float = Field(default=0.85, alias="MIN_SIGNAL_QUALITY")
    slippage_pips: float = Field(default=2.0, alias="SLIPPAGE_PIPS")
    spread_limit_pips: float = Field(default=2.5, alias="SPREAD_LIMIT_PIPS")
    cooldown_minutes: int = Field(default=15, alias="COOLDOWN_MINUTES")
    paper_trading: bool = Field(default=True, alias="PAPER_TRADING")
    model_dir: str = Field(default="backend/data/models", alias="MODEL_DIR")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_empty_optionals(cls, data):
        if not isinstance(data, dict):
            return data

        optional_aliases = {
            "MT5_LOGIN",
            "OPERATOR_API_KEY",
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID",
            "MT5_PASSWORD",
            "MT5_SERVER",
            "MT5_PATH",
        }
        optional_fields = {
            "mt5_login",
            "operator_api_key",
            "telegram_bot_token",
            "telegram_chat_id",
            "mt5_password",
            "mt5_server",
            "mt5_path",
        }

        for key in optional_aliases | optional_fields:
            if data.get(key) == "":
                data[key] = None

        return data


@lru_cache
def get_settings() -> Settings:
    return Settings()
