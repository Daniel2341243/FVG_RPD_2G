"""Load earnings events from supplementary YAML or Alpaca API."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from loguru import logger

from src.events.models import EventType, MarketEvent


def load_earnings_from_yaml(path: str | Path) -> list[MarketEvent]:
    """Load earnings dates from a YAML file.

    Expected format:
        AAPL:
          - "2025-01-30"
          - "2025-04-24"
        MSFT:
          - "2025-01-29"
    """
    path = Path(path)
    if not path.exists():
        logger.info(f"No earnings YAML found at {path}")
        return []

    with open(path) as f:
        data = yaml.safe_load(f) or {}

    events: list[MarketEvent] = []
    for symbol, dates in data.items():
        for d in dates:
            if isinstance(d, str):
                d = date.fromisoformat(d)
            events.append(
                MarketEvent(
                    event_type=EventType.EARNINGS,
                    event_date=d,
                    symbol=symbol.upper(),
                    description=f"{symbol.upper()} Earnings",
                )
            )

    logger.info(f"Loaded {len(events)} earnings events from {path}")
    return events
