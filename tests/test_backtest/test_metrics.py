"""Tests for performance metrics calculation."""

import pandas as pd
import pytest

from src.backtest.metrics import calculate_metrics
from src.backtest.portfolio import EquityPoint
from src.backtest.trade import Trade
from src.strategy.fvg_models import FVGDirection, FVGZone


def _make_fvg() -> FVGZone:
    return FVGZone(
        direction=FVGDirection.BULLISH,
        upper=102.0, lower=100.0,
        timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
        candle1_idx=0, candle3_idx=2, size_pct=2.0,
    )


def _make_closed_trade(entry: float, exit_price: float, shares: int = 10) -> Trade:
    t = Trade(
        symbol="AAPL",
        direction=FVGDirection.BULLISH,
        entry_price=entry,
        entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
        shares=shares,
        stop_price=entry * 0.98,
        target_price=entry * 1.04,
        fvg=_make_fvg(),
        bars_held=10,
    )
    t.close(exit_price, pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), "test")
    return t


class TestMetrics:
    def test_win_rate(self):
        trades = [
            _make_closed_trade(100, 104),  # Win
            _make_closed_trade(100, 104),  # Win
            _make_closed_trade(100, 98),   # Loss
        ]
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), 100060, 100060, 0),
        ]
        metrics = calculate_metrics(trades, equity, 100000)
        assert metrics.win_rate == pytest.approx(66.67, abs=0.1)
        assert metrics.total_trades == 3
        assert metrics.winning_trades == 2
        assert metrics.losing_trades == 1

    def test_profit_factor(self):
        trades = [
            _make_closed_trade(100, 104),  # +40
            _make_closed_trade(100, 98),   # -20
        ]
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), 100020, 100020, 0),
        ]
        metrics = calculate_metrics(trades, equity, 100000)
        assert metrics.profit_factor == pytest.approx(2.0)

    def test_max_drawdown(self):
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"), 110000, 110000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 09:32", tz="US/Eastern"), 99000, 99000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 09:33", tz="US/Eastern"), 105000, 105000, 0),
        ]
        metrics = calculate_metrics([], equity, 100000)
        # Peak was 110000, trough 99000. DD = (110000-99000)/110000 = 10%
        assert metrics.max_drawdown_pct == pytest.approx(10.0)

    def test_consecutive_losses(self):
        trades = [
            _make_closed_trade(100, 98),   # Loss
            _make_closed_trade(100, 98),   # Loss
            _make_closed_trade(100, 98),   # Loss
            _make_closed_trade(100, 104),  # Win
            _make_closed_trade(100, 98),   # Loss
        ]
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
        ]
        metrics = calculate_metrics(trades, equity, 100000)
        assert metrics.max_consecutive_losses == 3

    def test_no_trades(self):
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
        ]
        metrics = calculate_metrics([], equity, 100000)
        assert metrics.total_trades == 0
        assert metrics.win_rate == 0.0

    def test_total_return(self):
        equity = [
            EquityPoint(pd.Timestamp("2025-06-02 09:30", tz="US/Eastern"), 100000, 100000, 0),
            EquityPoint(pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), 110000, 110000, 0),
        ]
        metrics = calculate_metrics([], equity, 100000)
        assert metrics.total_return_pct == pytest.approx(10.0)
