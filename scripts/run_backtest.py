"""CLI script to run backtest."""

from __future__ import annotations

from datetime import date

import click
from loguru import logger

from src.backtest.engine import BacktestEngine
from src.config.loader import load_all
from src.data.storage import ParquetStorage
from src.log_setup.setup import setup_logging


@click.command()
@click.option("--symbols", required=True, help="Comma-separated symbols")
@click.option("--start", required=True, help="Start date YYYY-MM-DD")
@click.option("--end", required=True, help="End date YYYY-MM-DD")
@click.option("--report-dir", default="data/reports", help="Report output directory")
def main(symbols: str, start: str, end: str, report_dir: str) -> None:
    config = load_all()
    setup_logging(config.settings.logging, config.settings.storage.logs_dir)

    symbol_list = [s.strip().upper() for s in symbols.split(",")]
    start_date = date.fromisoformat(start)
    end_date = date.fromisoformat(end)

    storage = ParquetStorage(config.settings.storage.parquet_dir)
    engine = BacktestEngine(config.fvg, config.backtest, storage)

    logger.info(f"Running backtest: {symbol_list} from {start_date} to {end_date}")
    metrics = engine.run(symbol_list, start_date, end_date, report_dir)


if __name__ == "__main__":
    main()
