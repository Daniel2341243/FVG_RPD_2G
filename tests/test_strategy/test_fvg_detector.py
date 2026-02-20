"""Extensive tests for FVG detection algorithm."""

import numpy as np
import pandas as pd
import pytest

from src.config.models import FVGParameters
from src.strategy.fvg_detector import FVGDetector
from src.strategy.fvg_models import FVGDirection


def _make_df(bars: list[dict]) -> pd.DataFrame:
    """Create DataFrame from list of OHLCV dicts."""
    idx = pd.date_range("2025-06-02 09:30", periods=len(bars), freq="1min", tz="US/Eastern")
    df = pd.DataFrame(bars, index=idx)
    for col in ["open", "high", "low", "close", "volume"]:
        if col not in df.columns:
            if col == "volume":
                df[col] = 1000
            else:
                df[col] = 100.0
    return df


@pytest.fixture
def detector():
    return FVGDetector(FVGParameters(min_gap_pct=0.05, max_gap_pct=5.0))


@pytest.fixture
def wide_detector():
    """Detector that accepts very small and very large gaps."""
    return FVGDetector(FVGParameters(min_gap_pct=0.001, max_gap_pct=50.0))


class TestBullishFVG:
    def test_clear_bullish_gap(self, detector):
        bars = [
            {"open": 100, "high": 102, "low": 99, "close": 101},   # C1
            {"open": 101, "high": 104, "low": 101, "close": 103},  # C2
            {"open": 103, "high": 106, "low": 103, "close": 105},  # C3: low(103) > C1 high(102)
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 1
        assert fvgs[0].direction == FVGDirection.BULLISH
        assert fvgs[0].lower == 102  # C1 high
        assert fvgs[0].upper == 103  # C3 low

    def test_clear_bullish_gap_vectorized(self, detector):
        bars = [
            {"open": 100, "high": 102, "low": 99, "close": 101},
            {"open": 101, "high": 104, "low": 101, "close": 103},
            {"open": 103, "high": 106, "low": 103, "close": 105},
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs_vectorized(df)
        assert len(fvgs) == 1
        assert fvgs[0].direction == FVGDirection.BULLISH

    def test_bullish_gap_size_pct(self, detector):
        bars = [
            {"open": 100, "high": 100, "low": 99, "close": 100},
            {"open": 100, "high": 103, "low": 100, "close": 102},
            {"open": 102, "high": 105, "low": 102, "close": 104},
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 1
        assert fvgs[0].size_pct == pytest.approx((102 - 100) / 102 * 100, rel=1e-6)


class TestBearishFVG:
    def test_clear_bearish_gap(self, detector):
        bars = [
            {"open": 105, "high": 106, "low": 103, "close": 104},  # C1
            {"open": 104, "high": 104, "low": 100, "close": 101},  # C2
            {"open": 101, "high": 102, "low": 99, "close": 100},   # C3: high(102) < C1 low(103)
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 1
        assert fvgs[0].direction == FVGDirection.BEARISH
        assert fvgs[0].upper == 103  # C1 low
        assert fvgs[0].lower == 102  # C3 high

    def test_clear_bearish_gap_vectorized(self, detector):
        bars = [
            {"open": 105, "high": 106, "low": 103, "close": 104},
            {"open": 104, "high": 104, "low": 100, "close": 101},
            {"open": 101, "high": 102, "low": 99, "close": 100},
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs_vectorized(df)
        assert len(fvgs) == 1
        assert fvgs[0].direction == FVGDirection.BEARISH


class TestNoGap:
    def test_overlapping_candles(self, detector):
        bars = [
            {"open": 100, "high": 103, "low": 99, "close": 102},
            {"open": 102, "high": 104, "low": 101, "close": 103},
            {"open": 103, "high": 105, "low": 102, "close": 104},  # C3 low(102) < C1 high(103)
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 0

    def test_exact_touch_no_gap(self, wide_detector):
        """When C1.high == C3.low exactly, no gap exists."""
        bars = [
            {"open": 100, "high": 102, "low": 99, "close": 101},
            {"open": 101, "high": 104, "low": 101, "close": 103},
            {"open": 103, "high": 105, "low": 102, "close": 104},  # C3.low == C1.high
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        assert len(fvgs) == 0


class TestSizeFiltering:
    def test_gap_too_small(self):
        detector = FVGDetector(FVGParameters(min_gap_pct=1.0, max_gap_pct=5.0))
        bars = [
            {"open": 100, "high": 100.01, "low": 99, "close": 100},
            {"open": 100, "high": 101, "low": 100, "close": 100.5},
            {"open": 100.5, "high": 102, "low": 100.02, "close": 101},
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 0

    def test_gap_too_large(self):
        detector = FVGDetector(FVGParameters(min_gap_pct=0.05, max_gap_pct=1.0))
        bars = [
            {"open": 100, "high": 100, "low": 99, "close": 100},
            {"open": 100, "high": 110, "low": 100, "close": 105},
            {"open": 108, "high": 112, "low": 108, "close": 110},  # gap = 8 points = ~7.6%
        ]
        df = _make_df(bars)
        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) == 0


class TestEdgeCases:
    def test_less_than_3_bars(self, detector):
        bars = [
            {"open": 100, "high": 102, "low": 99, "close": 101},
            {"open": 101, "high": 104, "low": 101, "close": 103},
        ]
        df = _make_df(bars)
        assert detector.detect_fvgs(df) == []
        assert detector.detect_fvgs_vectorized(df) == []

    def test_empty_dataframe(self, detector):
        df = pd.DataFrame()
        assert detector.detect_fvgs(df) == []
        assert detector.detect_fvgs_vectorized(df) == []

    def test_nan_values(self, wide_detector):
        bars = [
            {"open": 100, "high": float("nan"), "low": 99, "close": 101},
            {"open": 101, "high": 104, "low": 101, "close": 103},
            {"open": 103, "high": 106, "low": 103, "close": 105},
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        # Should not crash; C1 has NaN high so no valid gap
        assert len(fvgs) == 0

    def test_doji_candles(self, wide_detector):
        """Doji: open == close, tiny body."""
        bars = [
            {"open": 100, "high": 101, "low": 99, "close": 100},   # Doji
            {"open": 101, "high": 103, "low": 101, "close": 101},  # Doji
            {"open": 103, "high": 104, "low": 102, "close": 103},  # C3.low(102) > C1.high(101)
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        assert len(fvgs) == 1


class TestMultipleFVGs:
    def test_two_bullish_fvgs(self, wide_detector):
        bars = [
            {"open": 100, "high": 101, "low": 99, "close": 100},
            {"open": 101, "high": 103, "low": 101, "close": 102},
            {"open": 103, "high": 105, "low": 102, "close": 104},  # Gap: 101-102
            {"open": 104, "high": 105, "low": 103, "close": 104},
            {"open": 104, "high": 107, "low": 104, "close": 106},
            {"open": 107, "high": 109, "low": 106, "close": 108},  # Gap: 105-106
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        bullish = [f for f in fvgs if f.direction == FVGDirection.BULLISH]
        assert len(bullish) == 2

    def test_mixed_bullish_and_bearish(self, wide_detector):
        bars = [
            {"open": 100, "high": 101, "low": 99, "close": 100},
            {"open": 101, "high": 103, "low": 101, "close": 102},
            {"open": 103, "high": 105, "low": 102, "close": 104},  # Bullish gap
            {"open": 104, "high": 105, "low": 103, "close": 103},
            {"open": 103, "high": 103, "low": 100, "close": 101},
            {"open": 101, "high": 102, "low": 99, "close": 100},   # Bearish gap
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        directions = {f.direction for f in fvgs}
        assert FVGDirection.BULLISH in directions
        assert FVGDirection.BEARISH in directions

    def test_iterative_matches_vectorized(self, detector):
        """Both detection methods should produce identical results."""
        np.random.seed(42)
        prices = [100.0]
        for _ in range(99):
            prices.append(prices[-1] + np.random.normal(0, 1))

        bars = []
        for p in prices:
            bars.append({
                "open": p,
                "high": p + abs(np.random.normal(0, 0.5)),
                "low": p - abs(np.random.normal(0, 0.5)),
                "close": p + np.random.normal(0, 0.3),
                "volume": 1000,
            })
        df = _make_df(bars)

        iterative = detector.detect_fvgs(df)
        vectorized = detector.detect_fvgs_vectorized(df)

        assert len(iterative) == len(vectorized)
        for it, vec in zip(iterative, vectorized, strict=True):
            assert it.direction == vec.direction
            assert it.upper == pytest.approx(vec.upper)
            assert it.lower == pytest.approx(vec.lower)


class TestFVGZoneProperties:
    def test_midpoint(self, wide_detector):
        bars = [
            {"open": 100, "high": 100, "low": 99, "close": 100},
            {"open": 100, "high": 104, "low": 100, "close": 102},
            {"open": 104, "high": 106, "low": 102, "close": 105},
        ]
        df = _make_df(bars)
        fvgs = wide_detector.detect_fvgs(df)
        assert len(fvgs) == 1
        assert fvgs[0].midpoint == pytest.approx(101.0)
        assert fvgs[0].size == pytest.approx(2.0)
