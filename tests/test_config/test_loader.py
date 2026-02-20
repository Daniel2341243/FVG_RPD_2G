"""Tests for configuration loader."""

from pathlib import Path

import yaml

from src.config.loader import load_all


def test_load_all(tmp_path: Path):
    """Test loading all config files."""
    settings = {
        "storage": {"parquet_dir": "test_data/parquet"},
        "logging": {"level": "DEBUG"},
        "alpaca": {"base_url": "https://paper-api.alpaca.markets"},
        "data": {"timeframes": ["1Min"]},
    }
    tickers = {"sp500_top": ["AAPL", "MSFT"], "index_etfs": ["SPY"]}
    parameters = {
        "fvg": {"min_gap_pct": 0.1, "max_gap_pct": 3.0},
        "backtest": {"initial_capital": 50000.0},
    }

    for name, data in [
        ("settings.yaml", settings),
        ("tickers.yaml", tickers),
        ("parameters.yaml", parameters),
    ]:
        with open(tmp_path / name, "w") as f:
            yaml.dump(data, f)

    config = load_all(tmp_path)

    assert config.settings.storage.parquet_dir == "test_data/parquet"
    assert config.settings.logging.level == "DEBUG"
    assert config.fvg.min_gap_pct == 0.1
    assert config.backtest.initial_capital == 50000.0
    assert "AAPL" in config.tickers.sp500_top
    assert "SPY" in config.tickers.index_etfs


def test_load_all_defaults(tmp_path: Path):
    """Test that missing keys get defaults."""
    for name in ["settings.yaml", "tickers.yaml", "parameters.yaml"]:
        with open(tmp_path / name, "w") as f:
            yaml.dump({}, f)

    config = load_all(tmp_path)
    assert config.settings.storage.parquet_dir == "data/parquet"
    assert config.fvg.min_gap_pct == 0.05
    assert config.backtest.initial_capital == 100000.0
