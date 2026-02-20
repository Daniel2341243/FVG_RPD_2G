"""Portfolio management for backtest."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from loguru import logger

from src.backtest.trade import Trade
from src.config.models import BacktestParameters
from src.strategy.fvg_models import FVGDirection, FVGEntrySignal


@dataclass
class EquityPoint:
    timestamp: pd.Timestamp
    equity: float
    cash: float
    open_positions: int


class Portfolio:
    """Tracks cash, positions, equity curve."""

    def __init__(self, params: BacktestParameters) -> None:
        self._params = params
        self._cash = params.initial_capital
        self._open_trades: list[Trade] = []
        self._closed_trades: list[Trade] = []
        self._equity_curve: list[EquityPoint] = []

    @property
    def cash(self) -> float:
        return self._cash

    @property
    def open_trades(self) -> list[Trade]:
        return self._open_trades

    @property
    def closed_trades(self) -> list[Trade]:
        return self._closed_trades

    @property
    def all_trades(self) -> list[Trade]:
        return self._closed_trades + self._open_trades

    @property
    def equity_curve(self) -> list[EquityPoint]:
        return self._equity_curve

    def can_open_trade(self) -> bool:
        return len(self._open_trades) < self._params.max_positions

    def calculate_shares(self, price: float) -> int:
        """Calculate position size based on config."""
        position_value = self._cash * (self._params.position_size_pct / 100)
        if price <= 0:
            return 0
        shares = int(position_value / price)
        return max(shares, 0)

    def open_trade(self, signal: FVGEntrySignal, symbol: str) -> Trade | None:
        """Open a new trade from a signal."""
        if not self.can_open_trade():
            return None

        price = signal.entry_price
        slippage = price * (self._params.slippage_pct / 100)
        if signal.direction == FVGDirection.BULLISH:
            entry_price = price + slippage
        else:
            entry_price = price - slippage

        shares = self.calculate_shares(entry_price)
        if shares <= 0:
            return None

        cost = entry_price * shares
        if cost > self._cash:
            shares = int(self._cash / entry_price)
            if shares <= 0:
                return None
            cost = entry_price * shares

        if signal.direction == FVGDirection.BULLISH:
            stop = entry_price * (1 - self._params.stop_loss_pct / 100)
            target = entry_price * (1 + self._params.take_profit_pct / 100)
        else:
            stop = entry_price * (1 + self._params.stop_loss_pct / 100)
            target = entry_price * (1 - self._params.take_profit_pct / 100)

        trade = Trade(
            symbol=symbol,
            direction=signal.direction,
            entry_price=entry_price,
            entry_time=signal.entry_time,
            shares=shares,
            stop_price=stop,
            target_price=target,
            fvg=signal.fvg,
        )

        self._cash -= cost
        self._open_trades.append(trade)
        logger.debug(f"Opened {signal.direction.value} trade: {symbol} @ {entry_price:.2f} x{shares}")
        return trade

    def update_trades(self, bar: pd.Series, timestamp: pd.Timestamp, symbol: str) -> None:
        """Check stops, targets, and timeouts for open trades."""
        trades_to_close: list[tuple[Trade, float, str]] = []

        for trade in self._open_trades:
            if trade.symbol != symbol:
                continue

            trade.bars_held += 1

            # Check stop loss
            if trade.direction == FVGDirection.BULLISH:
                if bar["low"] <= trade.stop_price:
                    trades_to_close.append((trade, trade.stop_price, "stop_loss"))
                    continue
                if bar["high"] >= trade.target_price:
                    trades_to_close.append((trade, trade.target_price, "take_profit"))
                    continue
            else:
                if bar["high"] >= trade.stop_price:
                    trades_to_close.append((trade, trade.stop_price, "stop_loss"))
                    continue
                if bar["low"] <= trade.target_price:
                    trades_to_close.append((trade, trade.target_price, "take_profit"))
                    continue

            # Check timeout
            if trade.bars_held >= self._params.max_hold_bars:
                trades_to_close.append((trade, bar["close"], "timeout"))

        for trade, exit_price, reason in trades_to_close:
            self._close_trade(trade, exit_price, timestamp, reason)

    def _close_trade(
        self, trade: Trade, exit_price: float, timestamp: pd.Timestamp, reason: str
    ) -> None:
        trade.close(exit_price, timestamp, reason)
        proceeds = exit_price * trade.shares
        if trade.direction == FVGDirection.BULLISH:
            self._cash += proceeds
        else:
            # Short: cash += entry_cost + pnl = entry*shares + (entry-exit)*shares
            self._cash += trade.entry_price * trade.shares + trade.pnl

        self._open_trades.remove(trade)
        self._closed_trades.append(trade)
        logger.debug(
            f"Closed {trade.symbol} ({reason}): PnL={trade.pnl:.2f} "
            f"({trade.pnl_pct:.2f}%)"
        )

    def close_all(self, prices: dict[str, float], timestamp: pd.Timestamp) -> None:
        """Close all remaining positions at given prices."""
        for trade in list(self._open_trades):
            price = prices.get(trade.symbol, trade.entry_price)
            self._close_trade(trade, price, timestamp, "end_of_backtest")

    def record_equity(self, timestamp: pd.Timestamp, prices: dict[str, float]) -> None:
        """Record current equity including mark-to-market open positions."""
        open_value = 0.0
        for trade in self._open_trades:
            price = prices.get(trade.symbol, trade.entry_price)
            if trade.direction == FVGDirection.BULLISH:
                open_value += price * trade.shares
            else:
                open_value += trade.entry_price * trade.shares + (trade.entry_price - price) * trade.shares

        self._equity_curve.append(
            EquityPoint(
                timestamp=timestamp,
                equity=self._cash + open_value,
                cash=self._cash,
                open_positions=len(self._open_trades),
            )
        )
