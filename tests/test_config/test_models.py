"""Tests for configuration models."""

import pytest
from pydantic import ValidationError

from src.config.models import (
    AppConfig,
    AppSettings,
    BacktestParameters,
    EnvSettings,
    FVGParameters,
    TickerUniverse,
)


class TestFVGParameters:
    def test_defaults(self):
        params = FVGParameters()
        assert params.min_gap_pct == 0.05
        assert params.max_gap_pct == 5.0
        assert params.max_age_bars == 50

    def test_custom_values(self):
        params = FVGParameters(min_gap_pct=0.1, max_gap_pct=3.0, max_age_bars=30)
        assert params.min_gap_pct == 0.1
        assert params.max_gap_pct == 3.0
        assert params.max_age_bars == 30

    def test_negative_gap_pct_rejected(self):
        with pytest.raises(ValidationError):
            FVGParameters(min_gap_pct=-0.1)

    def test_zero_gap_pct_rejected(self):
        with pytest.raises(ValidationError):
            FVGParameters(max_gap_pct=0)

    def test_zero_max_age_rejected(self):
        with pytest.raises(ValidationError):
            FVGParameters(max_age_bars=0)


class TestBacktestParameters:
    def test_defaults(self):
        params = BacktestParameters()
        assert params.initial_capital == 100000.0
        assert params.max_positions == 5

    def test_negative_capital_rejected(self):
        with pytest.raises(ValidationError):
            BacktestParameters(initial_capital=-1000)


class TestTickerUniverse:
    def test_all_tickers(self):
        universe = TickerUniverse(
            sp500_top=["AAPL", "MSFT"],
            index_etfs=["SPY"],
            sector_etfs=["XLK"],
            other_liquid=["COIN"],
        )
        assert universe.all_tickers == ["AAPL", "MSFT", "SPY", "XLK", "COIN"]

    def test_empty_universe(self):
        universe = TickerUniverse()
        assert universe.all_tickers == []


class TestAppConfig:
    def test_frozen(self):
        config = AppConfig(
            settings=AppSettings(),
            env=EnvSettings(),
            fvg=FVGParameters(),
            backtest=BacktestParameters(),
            tickers=TickerUniverse(),
        )
        with pytest.raises(ValidationError):
            config.fvg = FVGParameters(min_gap_pct=1.0)
