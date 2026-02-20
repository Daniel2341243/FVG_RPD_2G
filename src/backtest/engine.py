"""Event-driven backtest engine."""

from __future__ import annotations

from datetime import date

import pandas as pd
from loguru import logger

from src.backtest.metrics import PerformanceMetrics, calculate_metrics
from src.backtest.portfolio import Portfolio
from src.backtest.report import export_equity_csv, export_trades_csv, print_summary
from src.config.models import BacktestParameters, FVGParameters
from src.data.storage import ParquetStorage
from src.strategy.entry_signals import EntrySignalGenerator
from src.strategy.fvg_detector import FVGDetector
from src.strategy.fvg_models import FVGZone


class BacktestEngine:
    """Event-driven backtest engine processing 1-min bars chronologically."""

    def __init__(
        self,
        fvg_params: FVGParameters,
        bt_params: BacktestParameters,
        storage: ParquetStorage,
    ) -> None:
        self._fvg_params = fvg_params
        self._bt_params = bt_params
        self._storage = storage
        self._detector = FVGDetector(fvg_params)
        self._signal_gen = EntrySignalGenerator(fvg_params)
        self._portfolio = Portfolio(bt_params)

    def run(
        self,
        symbols: list[str],
        start: date,
        end: date,
        report_dir: str = "data/reports",
    ) -> PerformanceMetrics:
        """Run backtest over date range.

        1. Load data for all symbols
        2. Process bars chronologically (no look-ahead)
        3. At each bar: update stops/targets → detect FVGs → check entry signals
        """
        logger.info(f"Starting backtest: {symbols} from {start} to {end}")

        # Load all data
        symbol_data: dict[str, pd.DataFrame] = {}
        for symbol in symbols:
            df = self._storage.load(symbol, "1Min", start=start, end=end)
            if df.empty:
                logger.warning(f"No data for {symbol}, skipping")
                continue
            symbol_data[symbol] = df
            logger.info(f"Loaded {len(df)} bars for {symbol}")

        if not symbol_data:
            logger.error("No data loaded for any symbol")
            return PerformanceMetrics()

        # Build chronological bar index
        all_timestamps: set[pd.Timestamp] = set()
        for df in symbol_data.values():
            all_timestamps.update(df.index)
        sorted_timestamps = sorted(all_timestamps)

        logger.info(f"Processing {len(sorted_timestamps)} unique timestamps")

        # Track active FVGs per symbol
        active_fvgs: dict[str, list[FVGZone]] = {s: [] for s in symbol_data}
        # Track rolling windows for FVG detection
        bar_windows: dict[str, list[pd.Series]] = {s: [] for s in symbol_data}
        bar_counts: dict[str, int] = {s: 0 for s in symbol_data}

        last_prices: dict[str, float] = {}

        for ts in sorted_timestamps:
            for symbol, df in symbol_data.items():
                if ts not in df.index:
                    continue

                bar = df.loc[ts]
                if isinstance(bar, pd.DataFrame):
                    bar = bar.iloc[0]

                last_prices[symbol] = bar["close"]
                bar_counts[symbol] += 1

                # 1. Update stops/targets
                self._portfolio.update_trades(bar, ts, symbol)

                # 2. Detect FVGs using rolling window of 3 bars
                bar_windows[symbol].append(bar)
                if len(bar_windows[symbol]) > 3:
                    bar_windows[symbol] = bar_windows[symbol][-3:]

                if len(bar_windows[symbol]) == 3:
                    window_df = pd.DataFrame(bar_windows[symbol])
                    new_fvgs = self._detector.detect_fvgs(window_df)
                    for fvg in new_fvgs:
                        fvg.timestamp = ts
                        active_fvgs[symbol].append(fvg)

                # 3. Prune old FVGs
                active_fvgs[symbol] = [
                    f for f in active_fvgs[symbol]
                    if bar_counts[symbol] - f.candle3_idx <= self._fvg_params.max_age_bars
                    and not f.filled
                ]

                # 4. Check entry signals on active FVGs
                if not self._portfolio.can_open_trade():
                    continue

                if len(bar_windows[symbol]) >= 2:
                    prev_bar = bar_windows[symbol][-2]
                    current_bar = bar

                    for fvg in active_fvgs[symbol]:
                        signal = self._signal_gen.generate_signal(
                            fvg, prev_bar, current_bar,
                            bar_counts[symbol] - 1, bar_counts[symbol], ts,
                        )
                        if signal is not None:
                            trade = self._portfolio.open_trade(signal, symbol)
                            if trade is not None:
                                fvg.filled = True
                                break

            # Record equity periodically (every 30 min / 30 bars)
            if len(sorted_timestamps) > 0 and sorted_timestamps.index(ts) % 30 == 0:
                self._portfolio.record_equity(ts, last_prices)

        # Close remaining positions
        self._portfolio.close_all(last_prices, sorted_timestamps[-1] if sorted_timestamps else pd.Timestamp.now())

        # Final equity record
        if sorted_timestamps:
            self._portfolio.record_equity(sorted_timestamps[-1], last_prices)

        # Calculate and report metrics
        metrics = calculate_metrics(
            self._portfolio.all_trades,
            self._portfolio.equity_curve,
            self._bt_params.initial_capital,
        )

        print_summary(metrics)
        export_trades_csv(self._portfolio.closed_trades, f"{report_dir}/trades.csv")
        export_equity_csv(self._portfolio.equity_curve, f"{report_dir}/equity_curve.csv")

        return metrics
