"""FVG (Fair Value Gap) detection algorithm."""

from __future__ import annotations

from typing import cast

import pandas as pd

from src.config.models import FVGParameters
from src.strategy.fvg_models import FVGDirection, FVGZone


class FVGDetector:
    """Detects Fair Value Gaps in OHLCV data."""

    def __init__(self, params: FVGParameters) -> None:
        self._params = params

    def detect_fvgs(self, df: pd.DataFrame) -> list[FVGZone]:
        """Iterative FVG detection, processing one bar at a time.

        Suitable for backtest engine (no look-ahead).
        """
        if len(df) < 3:
            return []

        fvgs: list[FVGZone] = []

        for i in range(2, len(df)):
            c1 = df.iloc[i - 2]
            c2 = df.iloc[i - 1]
            c3 = df.iloc[i]

            if pd.isna(c1["high"]) or pd.isna(c1["low"]) or pd.isna(c3["high"]) or pd.isna(c3["low"]):
                continue

            c2_close = c2["close"]
            if pd.isna(c2_close) or c2_close == 0:
                continue

            # Bullish FVG: candle1.high < candle3.low
            if c1["high"] < c3["low"]:
                gap_lower = c1["high"]
                gap_upper = c3["low"]
                size_pct = (gap_upper - gap_lower) / c2_close * 100

                if self._params.min_gap_pct <= size_pct <= self._params.max_gap_pct:
                    fvgs.append(
                        FVGZone(
                            direction=FVGDirection.BULLISH,
                            upper=gap_upper,
                            lower=gap_lower,
                            timestamp=df.index[i - 1],
                            candle1_idx=i - 2,
                            candle3_idx=i,
                            size_pct=size_pct,
                        )
                    )

            # Bearish FVG: candle1.low > candle3.high
            if c1["low"] > c3["high"]:
                gap_upper = c1["low"]
                gap_lower = c3["high"]
                size_pct = (gap_upper - gap_lower) / c2_close * 100

                if self._params.min_gap_pct <= size_pct <= self._params.max_gap_pct:
                    fvgs.append(
                        FVGZone(
                            direction=FVGDirection.BEARISH,
                            upper=gap_upper,
                            lower=gap_lower,
                            timestamp=df.index[i - 1],
                            candle1_idx=i - 2,
                            candle3_idx=i,
                            size_pct=size_pct,
                        )
                    )

        return fvgs

    def detect_fvgs_vectorized(self, df: pd.DataFrame) -> list[FVGZone]:
        """Vectorized FVG detection using pandas shift() for batch scanning."""
        if len(df) < 3:
            return []

        c1_high = df["high"].shift(2)
        c1_low = df["low"].shift(2)
        c2_close = df["close"].shift(1)
        c3_high = df["high"]
        c3_low = df["low"]

        # Bullish: c1.high < c3.low
        bullish_mask = c1_high < c3_low
        bull_gap_lower = c1_high
        bull_gap_upper = c3_low
        bull_size_pct = (bull_gap_upper - bull_gap_lower) / c2_close * 100
        bullish_mask = bullish_mask & (bull_size_pct >= self._params.min_gap_pct) & (bull_size_pct <= self._params.max_gap_pct)
        bullish_mask = bullish_mask & c2_close.notna() & (c2_close != 0)

        # Bearish: c1.low > c3.high
        bearish_mask = c1_low > c3_high
        bear_gap_upper = c1_low
        bear_gap_lower = c3_high
        bear_size_pct = (bear_gap_upper - bear_gap_lower) / c2_close * 100
        bearish_mask = bearish_mask & (bear_size_pct >= self._params.min_gap_pct) & (bear_size_pct <= self._params.max_gap_pct)
        bearish_mask = bearish_mask & c2_close.notna() & (c2_close != 0)

        fvgs: list[FVGZone] = []

        for i in df.index[bullish_mask]:
            pos = cast(int, df.index.get_loc(i))
            fvgs.append(
                FVGZone(
                    direction=FVGDirection.BULLISH,
                    upper=float(c3_low.loc[i]),
                    lower=float(c1_high.loc[i]),
                    timestamp=pd.Timestamp(df.index[pos - 1]),
                    candle1_idx=pos - 2,
                    candle3_idx=pos,
                    size_pct=float(bull_size_pct.loc[i]),
                )
            )

        for i in df.index[bearish_mask]:
            pos = cast(int, df.index.get_loc(i))
            fvgs.append(
                FVGZone(
                    direction=FVGDirection.BEARISH,
                    upper=float(c1_low.loc[i]),
                    lower=float(c3_high.loc[i]),
                    timestamp=pd.Timestamp(df.index[pos - 1]),
                    candle1_idx=pos - 2,
                    candle3_idx=pos,
                    size_pct=float(bear_size_pct.loc[i]),
                )
            )

        fvgs.sort(key=lambda z: z.timestamp)
        return fvgs
