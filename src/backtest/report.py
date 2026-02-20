"""Backtest reporting: console summary + CSV exports."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from loguru import logger

from src.backtest.metrics import PerformanceMetrics
from src.backtest.portfolio import EquityPoint
from src.backtest.trade import Trade


def print_summary(metrics: PerformanceMetrics) -> None:
    """Print performance summary to console."""
    print("\n" + "=" * 60)
    print("BACKTEST RESULTS")
    print("=" * 60)
    print(f"Total Trades:          {metrics.total_trades}")
    print(f"Win Rate:              {metrics.win_rate:.1f}%")
    print(f"Winning Trades:        {metrics.winning_trades}")
    print(f"Losing Trades:         {metrics.losing_trades}")
    print(f"Total P&L:             ${metrics.total_pnl:,.2f}")
    print(f"Avg P&L per Trade:     ${metrics.avg_pnl:,.2f}")
    print(f"Avg Win:               ${metrics.avg_win:,.2f}")
    print(f"Avg Loss:              ${metrics.avg_loss:,.2f}")
    print(f"Profit Factor:         {metrics.profit_factor:.2f}")
    print(f"Sharpe Ratio:          {metrics.sharpe_ratio:.2f}")
    print(f"Sortino Ratio:         {metrics.sortino_ratio:.2f}")
    print(f"Max Drawdown:          {metrics.max_drawdown_pct:.2f}%")
    print(f"Max Consec. Losses:    {metrics.max_consecutive_losses}")
    print(f"Avg Bars Held:         {metrics.avg_bars_held:.1f}")
    print(f"Final Equity:          ${metrics.final_equity:,.2f}")
    print(f"Total Return:          {metrics.total_return_pct:.2f}%")
    print("=" * 60)


def export_trades_csv(trades: list[Trade], path: str | Path) -> None:
    """Export trade list to CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    records = []
    for t in trades:
        records.append({
            "symbol": t.symbol,
            "direction": t.direction.value,
            "entry_price": t.entry_price,
            "entry_time": t.entry_time,
            "exit_price": t.exit_price,
            "exit_time": t.exit_time,
            "shares": t.shares,
            "pnl": t.pnl,
            "pnl_pct": t.pnl_pct,
            "bars_held": t.bars_held,
            "exit_reason": t.exit_reason,
            "stop_price": t.stop_price,
            "target_price": t.target_price,
        })

    df = pd.DataFrame(records)
    df.to_csv(path, index=False)
    logger.info(f"Exported {len(records)} trades to {path}")


def export_equity_csv(equity_curve: list[EquityPoint], path: str | Path) -> None:
    """Export equity curve to CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    records = [
        {
            "timestamp": ep.timestamp,
            "equity": ep.equity,
            "cash": ep.cash,
            "open_positions": ep.open_positions,
        }
        for ep in equity_curve
    ]

    df = pd.DataFrame(records)
    df.to_csv(path, index=False)
    logger.info(f"Exported {len(records)} equity points to {path}")
