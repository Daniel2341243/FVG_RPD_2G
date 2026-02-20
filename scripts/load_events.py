"""CLI script to populate events database."""

from __future__ import annotations

from pathlib import Path

import click
from loguru import logger

from src.config.loader import load_all
from src.events.earnings import load_earnings_from_yaml
from src.events.macro import load_macro_events
from src.events.store import EventStore
from src.log_setup.setup import setup_logging


@click.command()
@click.option("--config-dir", default="config", help="Config directory path")
@click.option("--earnings-yaml", default=None, help="Path to earnings YAML file")
def main(config_dir: str, earnings_yaml: str | None) -> None:
    config = load_all(config_dir)
    setup_logging(config.settings.logging, config.settings.storage.logs_dir)

    store = EventStore(config.settings.storage.events_db)

    # Load macro events
    macro_events = load_macro_events(config_dir)
    store.insert_many(macro_events)

    # Load earnings if provided
    if earnings_yaml:
        earnings = load_earnings_from_yaml(earnings_yaml)
        store.insert_many(earnings)

    total = store.count()
    logger.info(f"Events database now contains {total} events")
    store.close()


if __name__ == "__main__":
    main()
