"""Entry signal generation based on FVG retest and confirmation."""

from __future__ import annotations

import pandas as pd

from src.config.models import FVGParameters
from src.strategy.fvg_models import FVGDirection, FVGEntrySignal, FVGZone


class EntrySignalGenerator:
    """Generates entry signals from FVG retest + confirmation patterns."""

    def __init__(self, params: FVGParameters) -> None:
        self._params = params

    def check_retest(self, fvg: FVGZone, bar: pd.Series) -> bool:
        """Check if C4 (bar) retests the FVG zone.

        A retest means the bar penetrates the FVG zone by at least
        retest_penetration_pct of the zone size.
        """
        zone_size = fvg.size
        if zone_size <= 0:
            return False

        min_penetration = zone_size * (self._params.retest_penetration_pct / 100)

        if fvg.direction == FVGDirection.BULLISH:
            # Price should come down into the FVG zone
            penetration = fvg.upper - bar["low"]
            return bool(penetration >= min_penetration and bar["low"] <= fvg.upper)

        else:
            # Price should come up into the FVG zone
            penetration = bar["high"] - fvg.lower
            return bool(penetration >= min_penetration and bar["high"] >= fvg.lower)

    def check_confirmation(
        self, fvg: FVGZone, c4: pd.Series, c5: pd.Series
    ) -> bool:
        """Check if C5 confirms the entry.

        C5 body must be > C4 body * c5_body_ratio, and C5 must close
        in the FVG direction.
        """
        c4_body = abs(c4["close"] - c4["open"])
        c5_body = abs(c5["close"] - c5["open"])

        if c4_body == 0:
            return bool(c5_body > 0)

        if c5_body < c4_body * self._params.c5_body_ratio:
            return False

        if fvg.direction == FVGDirection.BULLISH:
            return bool(c5["close"] > c5["open"])  # Green candle
        else:
            return bool(c5["close"] < c5["open"])  # Red candle

    def generate_signal(
        self,
        fvg: FVGZone,
        c4: pd.Series,
        c5: pd.Series,
        c4_idx: int,
        c5_idx: int,
        c5_time: pd.Timestamp,
    ) -> FVGEntrySignal | None:
        """Check retest + confirmation and generate signal if both pass."""
        if not self.check_retest(fvg, c4):
            return None

        if not self.check_confirmation(fvg, c4, c5):
            return None

        entry_price = c5["close"]

        return FVGEntrySignal(
            fvg=fvg,
            entry_price=entry_price,
            entry_time=c5_time,
            direction=fvg.direction,
            retest_bar_idx=c4_idx,
            confirmation_bar_idx=c5_idx,
        )
