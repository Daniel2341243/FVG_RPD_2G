"""Tests for entry signal generation."""

import pandas as pd
import pytest

from src.config.models import FVGParameters
from src.strategy.entry_signals import EntrySignalGenerator
from src.strategy.fvg_detector import FVGDetector
from src.strategy.fvg_models import FVGDirection, FVGZone


def _make_df(bars: list[dict]) -> pd.DataFrame:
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
def params():
    return FVGParameters(
        min_gap_pct=0.001,
        max_gap_pct=50.0,
        retest_penetration_pct=25.0,
        c5_body_ratio=1.0,
    )


@pytest.fixture
def signal_gen(params):
    return EntrySignalGenerator(params)


class TestCheckRetest:
    def test_bullish_retest_sufficient_penetration(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0,
            lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0,
            candle3_idx=2,
            size_pct=3.0,
        )
        # Bar dips into FVG zone: low=102 means penetration = 103-102 = 1.0
        # Zone size = 3.0, 25% = 0.75. 1.0 >= 0.75 → pass
        bar = pd.Series({"open": 104, "high": 105, "low": 102, "close": 103})
        assert signal_gen.check_retest(fvg, bar)

    def test_bullish_retest_insufficient_penetration(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0,
            lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0,
            candle3_idx=2,
            size_pct=3.0,
        )
        # Bar barely touches: low=102.9, penetration = 0.1, 25% of 3 = 0.75
        bar = pd.Series({"open": 104, "high": 105, "low": 102.9, "close": 104})
        assert not signal_gen.check_retest(fvg, bar)

    def test_bearish_retest_sufficient_penetration(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BEARISH,
            upper=103.0,
            lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0,
            candle3_idx=2,
            size_pct=3.0,
        )
        # Bar goes up into zone: high=101, penetration = 101-100 = 1.0 >= 0.75
        bar = pd.Series({"open": 99, "high": 101, "low": 98, "close": 99})
        assert signal_gen.check_retest(fvg, bar)

    def test_bearish_retest_insufficient(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BEARISH,
            upper=103.0,
            lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0,
            candle3_idx=2,
            size_pct=3.0,
        )
        bar = pd.Series({"open": 99, "high": 100.1, "low": 98, "close": 99})
        assert not signal_gen.check_retest(fvg, bar)


class TestCheckConfirmation:
    def test_bullish_confirmation(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 103, "high": 104, "low": 102, "close": 102.5})
        c5 = pd.Series({"open": 102.5, "high": 104, "low": 102, "close": 103.5})
        # C4 body = 0.5, C5 body = 1.0. ratio >= 1.0 and green candle → pass
        assert signal_gen.check_confirmation(fvg, c4, c5)

    def test_bullish_confirmation_wrong_direction(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 103, "high": 104, "low": 102, "close": 102.5})
        c5 = pd.Series({"open": 103.5, "high": 104, "low": 102, "close": 102})  # Red candle
        assert not signal_gen.check_confirmation(fvg, c4, c5)

    def test_c5_body_too_small(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 103, "high": 104, "low": 102, "close": 102})  # body = 1.0
        c5 = pd.Series({"open": 102, "high": 103, "low": 101.5, "close": 102.5})  # body = 0.5 < 1.0*1.0
        assert not signal_gen.check_confirmation(fvg, c4, c5)

    def test_doji_c4(self, signal_gen):
        """When C4 is a doji (body=0), any C5 with body>0 should confirm."""
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 102, "high": 103, "low": 101, "close": 102})  # doji
        c5 = pd.Series({"open": 102, "high": 103, "low": 101, "close": 102.5})
        assert signal_gen.check_confirmation(fvg, c4, c5)


class TestGenerateSignal:
    def test_full_signal_bullish(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 104, "high": 105, "low": 102, "close": 103})
        c5 = pd.Series({"open": 103, "high": 105, "low": 102, "close": 104.5})
        c5_time = pd.Timestamp("2025-06-02 09:35", tz="US/Eastern")

        signal = signal_gen.generate_signal(fvg, c4, c5, 3, 4, c5_time)
        assert signal is not None
        assert signal.direction == FVGDirection.BULLISH
        assert signal.entry_price == 104.5
        assert signal.entry_time == c5_time

    def test_no_signal_without_retest(self, signal_gen):
        fvg = FVGZone(
            direction=FVGDirection.BULLISH,
            upper=103.0, lower=100.0,
            timestamp=pd.Timestamp("2025-06-02 09:31", tz="US/Eastern"),
            candle1_idx=0, candle3_idx=2, size_pct=3.0,
        )
        c4 = pd.Series({"open": 104, "high": 106, "low": 104, "close": 105})  # No penetration
        c5 = pd.Series({"open": 105, "high": 107, "low": 104, "close": 106})
        c5_time = pd.Timestamp("2025-06-02 09:35", tz="US/Eastern")

        signal = signal_gen.generate_signal(fvg, c4, c5, 3, 4, c5_time)
        assert signal is None


class TestEndToEnd:
    def test_detect_retest_confirm(self, params):
        """Full pipeline: DataFrame → FVG → retest → confirm → signal."""
        detector = FVGDetector(params)
        signal_gen = EntrySignalGenerator(params)

        bars = [
            {"open": 100, "high": 101, "low": 99, "close": 100},     # C1
            {"open": 101, "high": 104, "low": 101, "close": 103},    # C2
            {"open": 103, "high": 106, "low": 102, "close": 105},    # C3: bullish FVG [101, 102]
            {"open": 103, "high": 103, "low": 101.5, "close": 102},  # C4: retest, body=1.0
            {"open": 102, "high": 104, "low": 101, "close": 103.5},  # C5: green, body=1.5 >= 1.0
        ]
        df = _make_df(bars)

        fvgs = detector.detect_fvgs(df)
        assert len(fvgs) >= 1

        bullish_fvg = [f for f in fvgs if f.direction == FVGDirection.BULLISH][0]

        c4 = df.iloc[3]
        c5 = df.iloc[4]
        signal = signal_gen.generate_signal(
            bullish_fvg, c4, c5, 3, 4, df.index[4]
        )
        assert signal is not None
        assert signal.direction == FVGDirection.BULLISH
