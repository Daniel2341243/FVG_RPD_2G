"""Models for FVG detection and entry signals."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import pandas as pd


class FVGDirection(StrEnum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"


@dataclass
class FVGZone:
    direction: FVGDirection
    upper: float  # Top of gap zone
    lower: float  # Bottom of gap zone
    timestamp: pd.Timestamp  # Timestamp of candle 2 (middle candle)
    candle1_idx: int  # Index position in DataFrame
    candle3_idx: int
    size_pct: float  # Gap size as % of candle2 close
    filled: bool = False
    fill_timestamp: pd.Timestamp | None = None

    @property
    def midpoint(self) -> float:
        return (self.upper + self.lower) / 2

    @property
    def size(self) -> float:
        return self.upper - self.lower


@dataclass
class FVGEntrySignal:
    fvg: FVGZone
    entry_price: float
    entry_time: pd.Timestamp
    direction: FVGDirection
    retest_bar_idx: int
    confirmation_bar_idx: int
