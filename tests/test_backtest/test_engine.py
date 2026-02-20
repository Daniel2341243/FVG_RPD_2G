"""Tests for backtest engine."""

import pandas as pd

from src.backtest.engine import BacktestEngine
from src.config.models import BacktestParameters, FVGParameters
from src.data.storage import ParquetStorage


def _generate_synthetic_data(n_bars: int = 100) -> pd.DataFrame:
    """Generate synthetic OHLCV data with some FVG patterns baked in."""
    import numpy as np
    np.random.seed(42)

    idx = pd.date_range("2025-06-02 09:30", periods=n_bars, freq="1min", tz="US/Eastern")
    prices = [100.0]
    for i in range(1, n_bars):
        change = np.random.normal(0, 0.3)
        # Inject a strong uptrend gap at bar 20-22
        if i == 21 or i == 22:
            change = 1.5
        # Inject a pullback at bar 25
        elif i == 25:
            change = -1.0
        # And recovery
        elif i == 26:
            change = 1.2

        prices.append(prices[-1] + change)

    bars = []
    for p in prices:
        o = p
        h = p + abs(np.random.normal(0, 0.2))
        low = p - abs(np.random.normal(0, 0.2))
        c = p + np.random.normal(0, 0.1)
        bars.append({"open": o, "high": h, "low": low, "close": c, "volume": 1000})

    return pd.DataFrame(bars, index=idx)


class TestBacktestEngine:
    def test_engine_runs_without_error(self, tmp_path):
        """Engine should run end-to-end with synthetic data."""
        storage = ParquetStorage(str(tmp_path / "parquet"))
        df = _generate_synthetic_data(200)
        storage.save("TEST", "1Min", df)

        fvg_params = FVGParameters(
            min_gap_pct=0.01,
            max_gap_pct=50.0,
            retest_penetration_pct=10.0,
            c5_body_ratio=0.5,
            max_age_bars=50,
        )
        bt_params = BacktestParameters(
            initial_capital=100000.0,
            max_positions=3,
            position_size_pct=10.0,
            stop_loss_pct=2.0,
            take_profit_pct=4.0,
            slippage_pct=0.01,
        )

        engine = BacktestEngine(fvg_params, bt_params, storage)
        from datetime import date
        metrics = engine.run(
            ["TEST"],
            date(2025, 6, 2),
            date(2025, 6, 3),
            str(tmp_path / "reports"),
        )

        assert metrics is not None
        assert metrics.final_equity > 0

    def test_no_data_returns_empty_metrics(self, tmp_path):
        storage = ParquetStorage(str(tmp_path / "parquet"))
        fvg_params = FVGParameters()
        bt_params = BacktestParameters()

        engine = BacktestEngine(fvg_params, bt_params, storage)
        from datetime import date
        metrics = engine.run(["FAKE"], date(2025, 1, 1), date(2025, 1, 2))

        assert metrics.total_trades == 0

    def test_no_lookahead(self, tmp_path):
        """Verify the engine doesn't access future data.

        We do this by checking that trades are only opened after the FVG candles.
        """
        storage = ParquetStorage(str(tmp_path / "parquet"))
        df = _generate_synthetic_data(200)
        storage.save("TEST", "1Min", df)

        fvg_params = FVGParameters(
            min_gap_pct=0.01,
            max_gap_pct=50.0,
            retest_penetration_pct=10.0,
            c5_body_ratio=0.5,
        )
        bt_params = BacktestParameters(
            initial_capital=100000.0,
            slippage_pct=0.0,
        )

        engine = BacktestEngine(fvg_params, bt_params, storage)
        from datetime import date
        engine.run(["TEST"], date(2025, 6, 2), date(2025, 6, 3), str(tmp_path / "reports"))

        for trade in engine._portfolio.all_trades:
            # Entry time must be after the FVG timestamp
            assert trade.entry_time >= trade.fvg.timestamp
