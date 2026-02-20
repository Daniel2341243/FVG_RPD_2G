"""Configuration loader: reads YAML files and returns a frozen AppConfig."""

from __future__ import annotations

from pathlib import Path

import yaml

from src.config.models import (
    AppConfig,
    AppSettings,
    BacktestParameters,
    EnvSettings,
    FVGParameters,
    TickerUniverse,
)


def _load_yaml(path: Path) -> dict:
    with open(path) as f:
        return yaml.safe_load(f) or {}


def load_all(config_dir: str | Path = "config") -> AppConfig:
    """Load all configuration files and return a frozen AppConfig."""
    config_dir = Path(config_dir)

    settings_data = _load_yaml(config_dir / "settings.yaml")
    tickers_data = _load_yaml(config_dir / "tickers.yaml")
    params_data = _load_yaml(config_dir / "parameters.yaml")

    return AppConfig(
        settings=AppSettings(**settings_data),
        env=EnvSettings(),
        fvg=FVGParameters(**params_data.get("fvg", {})),
        backtest=BacktestParameters(**params_data.get("backtest", {})),
        tickers=TickerUniverse(**tickers_data),
    )
