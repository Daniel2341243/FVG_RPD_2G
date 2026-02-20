"""Tests for Portfolio management."""

import pandas as pd
import pytest

from src.backtest.portfolio import Portfolio
from src.config.models import BacktestParameters
from src.strategy.fvg_models import FVGDirection, FVGEntrySignal, FVGZone


def _make_fvg(direction=FVGDirection.BULLISH) -> FVGZone:
    return FVGZone(
        direction=direction,
        upper=102.0, lower=100.0,
        timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
        candle1_idx=0, candle3_idx=2, size_pct=2.0,
    )


def _make_signal(direction=FVGDirection.BULLISH, price=101.0) -> FVGEntrySignal:
    return FVGEntrySignal(
        fvg=_make_fvg(direction),
        entry_price=price,
        entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
        direction=direction,
        retest_bar_idx=3,
        confirmation_bar_idx=4,
    )


@pytest.fixture
def portfolio():
    return Portfolio(BacktestParameters(
        initial_capital=100000.0,
        max_positions=2,
        position_size_pct=10.0,
        stop_loss_pct=2.0,
        take_profit_pct=4.0,
        slippage_pct=0.0,
    ))


class TestPortfolio:
    def test_open_trade_deducts_cash(self, portfolio):
        signal = _make_signal(price=100.0)
        trade = portfolio.open_trade(signal, "AAPL")
        assert trade is not None
        assert portfolio.cash < 100000.0
        assert len(portfolio.open_trades) == 1

    def test_max_positions_respected(self, portfolio):
        s1 = _make_signal(price=100.0)
        s2 = _make_signal(price=100.0)
        s3 = _make_signal(price=100.0)

        portfolio.open_trade(s1, "AAPL")
        portfolio.open_trade(s2, "MSFT")
        trade3 = portfolio.open_trade(s3, "GOOGL")
        assert trade3 is None
        assert len(portfolio.open_trades) == 2

    def test_stop_loss_triggers(self, portfolio):
        signal = _make_signal(price=100.0)
        trade = portfolio.open_trade(signal, "AAPL")
        assert trade is not None

        # Bar that hits stop loss (stop at 98.0 for 2% stop)
        bar = pd.Series({"open": 99, "high": 99.5, "low": 97.5, "close": 98.0})
        ts = pd.Timestamp("2025-06-02 09:36", tz="US/Eastern")
        portfolio.update_trades(bar, ts, "AAPL")

        assert len(portfolio.open_trades) == 0
        assert len(portfolio.closed_trades) == 1
        assert portfolio.closed_trades[0].exit_reason == "stop_loss"

    def test_take_profit_triggers(self, portfolio):
        signal = _make_signal(price=100.0)
        portfolio.open_trade(signal, "AAPL")

        # Bar that hits target (target at 104.0 for 4% TP)
        bar = pd.Series({"open": 103, "high": 105, "low": 103, "close": 104.5})
        ts = pd.Timestamp("2025-06-02 09:36", tz="US/Eastern")
        portfolio.update_trades(bar, ts, "AAPL")

        assert len(portfolio.open_trades) == 0
        assert portfolio.closed_trades[0].exit_reason == "take_profit"

    def test_close_all(self, portfolio):
        portfolio.open_trade(_make_signal(price=100.0), "AAPL")
        portfolio.open_trade(_make_signal(price=50.0), "MSFT")

        prices = {"AAPL": 101.0, "MSFT": 51.0}
        ts = pd.Timestamp("2025-06-02 15:59", tz="US/Eastern")
        portfolio.close_all(prices, ts)

        assert len(portfolio.open_trades) == 0
        assert len(portfolio.closed_trades) == 2

    def test_calculate_shares(self, portfolio):
        shares = portfolio.calculate_shares(100.0)
        # 10% of 100K = 10K, 10K / 100 = 100 shares
        assert shares == 100

    def test_equity_recording(self, portfolio):
        portfolio.record_equity(
            pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"),
            {},
        )
        assert len(portfolio.equity_curve) == 1
        assert portfolio.equity_curve[0].equity == 100000.0
