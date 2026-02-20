"""Tests for Trade model."""

import pandas as pd

from src.backtest.trade import Trade
from src.strategy.fvg_models import FVGDirection, FVGZone


def _make_fvg() -> FVGZone:
    return FVGZone(
        direction=FVGDirection.BULLISH,
        upper=102.0,
        lower=100.0,
        timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
        candle1_idx=0,
        candle3_idx=2,
        size_pct=2.0,
    )


class TestTrade:
    def test_bullish_pnl_win(self):
        trade = Trade(
            symbol="AAPL",
            direction=FVGDirection.BULLISH,
            entry_price=100.0,
            entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
            shares=10,
            stop_price=98.0,
            target_price=104.0,
            fvg=_make_fvg(),
        )
        trade.close(104.0, pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), "take_profit")
        assert trade.pnl == 40.0
        assert trade.is_winner
        assert not trade.is_open

    def test_bullish_pnl_loss(self):
        trade = Trade(
            symbol="AAPL",
            direction=FVGDirection.BULLISH,
            entry_price=100.0,
            entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
            shares=10,
            stop_price=98.0,
            target_price=104.0,
            fvg=_make_fvg(),
        )
        trade.close(98.0, pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), "stop_loss")
        assert trade.pnl == -20.0
        assert not trade.is_winner

    def test_bearish_pnl_win(self):
        fvg = FVGZone(
            direction=FVGDirection.BEARISH,
            upper=102.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=2.0,
        )
        trade = Trade(
            symbol="AAPL",
            direction=FVGDirection.BEARISH,
            entry_price=100.0,
            entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
            shares=10,
            stop_price=102.0,
            target_price=96.0,
            fvg=fvg,
        )
        trade.close(96.0, pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), "take_profit")
        assert trade.pnl == 40.0
        assert trade.is_winner

    def test_open_trade_pnl_zero(self):
        trade = Trade(
            symbol="AAPL",
            direction=FVGDirection.BULLISH,
            entry_price=100.0,
            entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
            shares=10,
            stop_price=98.0,
            target_price=104.0,
            fvg=_make_fvg(),
        )
        assert trade.pnl == 0.0
        assert trade.is_open

    def test_pnl_pct(self):
        trade = Trade(
            symbol="AAPL",
            direction=FVGDirection.BULLISH,
            entry_price=100.0,
            entry_time=pd.Timestamp("2025-06-02 09:35", tz="US/Eastern"),
            shares=10,
            stop_price=98.0,
            target_price=104.0,
            fvg=_make_fvg(),
        )
        trade.close(102.0, pd.Timestamp("2025-06-02 10:00", tz="US/Eastern"), "target")
        assert trade.pnl_pct == 2.0
