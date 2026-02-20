"""Trade model for backtest."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from src.strategy.fvg_models import FVGDirection, FVGZone


@dataclass
class Trade:
    symbol: str
    direction: FVGDirection
    entry_price: float
    entry_time: pd.Timestamp
    shares: int
    stop_price: float
    target_price: float
    fvg: FVGZone
    exit_price: float | None = None
    exit_time: pd.Timestamp | None = None
    exit_reason: str = ""
    bars_held: int = 0
    event_flags: list[str] = field(default_factory=list)

    @property
    def is_open(self) -> bool:
        return self.exit_price is None

    @property
    def pnl(self) -> float:
        if self.exit_price is None:
            return 0.0
        if self.direction == FVGDirection.BULLISH:
            return (self.exit_price - self.entry_price) * self.shares
        else:
            return (self.entry_price - self.exit_price) * self.shares

    @property
    def pnl_pct(self) -> float:
        if self.exit_price is None:
            return 0.0
        cost = self.entry_price * self.shares
        if cost == 0:
            return 0.0
        return self.pnl / cost * 100

    @property
    def is_winner(self) -> bool:
        return self.pnl > 0

    def close(self, price: float, time: pd.Timestamp, reason: str) -> None:
        self.exit_price = price
        self.exit_time = time
        self.exit_reason = reason
