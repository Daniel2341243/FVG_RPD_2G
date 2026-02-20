"""CLI script to fetch historical bar data from Alpaca."""

from __future__ import annotations

from datetime import datetime

import click
from loguru import logger

from src.config.loader import load_all
from src.data.fetcher import HistoricalDataFetcher
from src.data.models import TimeframeEnum
from src.data.storage import ParquetStorage
from src.log_setup.setup import setup_logging


@click.command()
@click.option("--symbols", default=None, help="Comma-separated symbols (default: all from config)")
@click.option("--timeframes", default=None, help="Comma-separated timeframes (default: all from config)")
@click.option("--start", default=None, help="Start date YYYY-MM-DD")
@click.option("--end", default=None, help="End date YYYY-MM-DD")
def main(
    symbols: str | None,
    timeframes: str | None,
    start: str | None,
    end: str | None,
) -> None:
    config = load_all()
    setup_logging(config.settings.logging, config.settings.storage.logs_dir)

    if symbols:
        symbol_list = [s.strip().upper() for s in symbols.split(",")]
    else:
        symbol_list = config.tickers.all_tickers

    if timeframes:
        tf_list = [TimeframeEnum(t.strip()) for t in timeframes.split(",")]
    else:
        tf_list = [TimeframeEnum(t) for t in config.settings.data.timeframes]

    start_dt = datetime.strptime(start, "%Y-%m-%d") if start else datetime.strptime(config.settings.data.default_start, "%Y-%m-%d")
    end_dt = datetime.strptime(end, "%Y-%m-%d") if end else datetime.strptime(config.settings.data.default_end, "%Y-%m-%d")

    storage = ParquetStorage(config.settings.storage.parquet_dir)
    fetcher = HistoricalDataFetcher(config.env, config.settings.alpaca, storage)

    logger.info(f"Fetching {len(symbol_list)} symbols, {len(tf_list)} timeframes")
    results = fetcher.fetch_all(symbol_list, tf_list, start_dt, end_dt)

    total_bars = sum(results.values())
    logger.info(f"Done: {total_bars} total new bars across {len(results)} symbols")


if __name__ == "__main__":
    main()
