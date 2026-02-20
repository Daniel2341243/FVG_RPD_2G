"""Performance metrics calculation for backtests."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.backtest.portfolio import EquityPoint
from src.backtest.trade import Trade
from src.utils.constants import TRADING_DAYS_PER_YEAR


@dataclass
class PerformanceMetrics:
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    total_pnl: float = 0.0
    avg_pnl: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    profit_factor: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown_pct: float = 0.0
    max_consecutive_losses: int = 0
    avg_bars_held: float = 0.0
    final_equity: float = 0.0
    total_return_pct: float = 0.0


def calculate_metrics(
    trades: list[Trade],
    equity_curve: list[EquityPoint],
    initial_capital: float,
) -> PerformanceMetrics:
    """Calculate comprehensive performance metrics."""
    metrics = PerformanceMetrics()
    metrics.final_equity = equity_curve[-1].equity if equity_curve else initial_capital
    metrics.total_return_pct = (metrics.final_equity - initial_capital) / initial_capital * 100

    # Drawdown from equity curve (computed regardless of trades)
    if equity_curve:
        equities = [ep.equity for ep in equity_curve]
        peak = equities[0]
        max_dd = 0.0
        for eq in equities:
            peak = max(peak, eq)
            dd = (peak - eq) / peak * 100
            max_dd = max(max_dd, dd)
        metrics.max_drawdown_pct = max_dd

    # Sharpe & Sortino from equity curve returns
    if len(equity_curve) > 1:
        equities_arr = np.array([ep.equity for ep in equity_curve])
        returns = np.diff(equities_arr) / equities_arr[:-1]

        if len(returns) > 1 and np.std(returns) > 0:
            metrics.sharpe_ratio = (
                np.mean(returns) / np.std(returns) * np.sqrt(TRADING_DAYS_PER_YEAR)
            )

            downside = returns[returns < 0]
            if len(downside) > 0 and np.std(downside) > 0:
                metrics.sortino_ratio = (
                    np.mean(returns) / np.std(downside) * np.sqrt(TRADING_DAYS_PER_YEAR)
                )

    if not trades:
        return metrics

    closed = [t for t in trades if not t.is_open]
    if not closed:
        return metrics

    metrics.total_trades = len(closed)
    metrics.winning_trades = sum(1 for t in closed if t.is_winner)
    metrics.losing_trades = metrics.total_trades - metrics.winning_trades
    metrics.win_rate = metrics.winning_trades / metrics.total_trades * 100

    pnls = [t.pnl for t in closed]
    metrics.total_pnl = sum(pnls)
    metrics.avg_pnl = float(np.mean(pnls))

    wins = [t.pnl for t in closed if t.is_winner]
    losses = [t.pnl for t in closed if not t.is_winner]

    metrics.avg_win = float(np.mean(wins)) if wins else 0.0
    metrics.avg_loss = float(np.mean(losses)) if losses else 0.0

    gross_profit = sum(wins) if wins else 0.0
    gross_loss = abs(sum(losses)) if losses else 0.0
    metrics.profit_factor = gross_profit / gross_loss if gross_loss > 0 else float("inf")

    metrics.avg_bars_held = float(np.mean([t.bars_held for t in closed]))

    # Max consecutive losses
    max_consec = 0
    current_consec = 0
    for t in closed:
        if not t.is_winner:
            current_consec += 1
            max_consec = max(max_consec, current_consec)
        else:
            current_consec = 0
    metrics.max_consecutive_losses = max_consec

    return metrics
