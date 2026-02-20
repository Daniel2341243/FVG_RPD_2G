"""Pydantic models for application configuration."""

from __future__ import annotations

from pydantic import BaseModel, SecretStr, field_validator
from pydantic_settings import BaseSettings


class StorageSettings(BaseModel):
    parquet_dir: str = "data/parquet"
    events_db: str = "data/events.db"
    logs_dir: str = "logs"


class LoggingSettings(BaseModel):
    level: str = "INFO"
    rotation: str = "10 MB"
    retention: str = "7 days"
    format: str = (
        "{time:YYYY-MM-DD HH:mm:ss} | {level:<8} | {name}:{function}:{line} | {message}"
    )


class AlpacaSettings(BaseModel):
    base_url: str = "https://paper-api.alpaca.markets"
    max_bars_per_request: int = 10000
    rate_limit_per_minute: int = 200
    retry_attempts: int = 3
    retry_backoff: float = 2.0


class DataSettings(BaseModel):
    timeframes: list[str] = ["1Min", "5Min", "15Min", "1Hour"]
    default_start: str = "2025-01-01"
    default_end: str = "2026-02-20"


class AppSettings(BaseModel):
    storage: StorageSettings = StorageSettings()
    logging: LoggingSettings = LoggingSettings()
    alpaca: AlpacaSettings = AlpacaSettings()
    data: DataSettings = DataSettings()


class EnvSettings(BaseSettings):
    alpaca_api_key: SecretStr = SecretStr("")
    alpaca_api_secret: SecretStr = SecretStr("")
    alpaca_base_url: str = "https://paper-api.alpaca.markets"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


class FVGParameters(BaseModel):
    min_gap_pct: float = 0.05
    max_gap_pct: float = 5.0
    retest_penetration_pct: float = 25.0
    c5_body_ratio: float = 1.0
    max_age_bars: int = 50

    @field_validator("min_gap_pct", "max_gap_pct")
    @classmethod
    def validate_gap_pct(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Gap percentage must be positive")
        return v

    @field_validator("max_age_bars")
    @classmethod
    def validate_max_age(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Max age must be at least 1")
        return v


class BacktestParameters(BaseModel):
    initial_capital: float = 100000.0
    max_positions: int = 5
    position_size_pct: float = 5.0
    stop_loss_pct: float = 2.0
    take_profit_pct: float = 4.0
    max_hold_bars: int = 390
    slippage_pct: float = 0.02
    commission_per_share: float = 0.0

    @field_validator("initial_capital")
    @classmethod
    def validate_capital(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Initial capital must be positive")
        return v


class TickerUniverse(BaseModel):
    sp500_top: list[str] = []
    index_etfs: list[str] = []
    sector_etfs: list[str] = []
    other_liquid: list[str] = []

    @property
    def all_tickers(self) -> list[str]:
        return self.sp500_top + self.index_etfs + self.sector_etfs + self.other_liquid


class AppConfig(BaseModel):
    """Frozen top-level configuration combining all settings."""

    model_config = {"frozen": True}

    settings: AppSettings
    env: EnvSettings
    fvg: FVGParameters
    backtest: BacktestParameters
    tickers: TickerUniverse
