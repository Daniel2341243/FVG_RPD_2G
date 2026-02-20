"""Load macro events (FOMC, CPI, NFP) from events_calendar.yaml."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from loguru import logger

from src.events.models import EventType, MarketEvent


def load_macro_events(config_dir: str | Path = "config") -> list[MarketEvent]:
    """Load FOMC, CPI, NFP dates from events_calendar.yaml."""
    path = Path(config_dir) / "events_calendar.yaml"
    with open(path) as f:
        data = yaml.safe_load(f) or {}

    events: list[MarketEvent] = []

    type_map = {
        "fomc_dates": (EventType.FOMC, "FOMC Meeting"),
        "cpi_dates": (EventType.CPI, "CPI Release"),
        "nfp_dates": (EventType.NFP, "Non-Farm Payrolls"),
    }

    for key, (event_type, description) in type_map.items():
        dates = data.get(key, [])
        for d in dates:
            if isinstance(d, str):
                d = date.fromisoformat(d)
            events.append(
                MarketEvent(
                    event_type=event_type,
                    event_date=d,
                    description=description,
                )
            )

    logger.info(f"Loaded {len(events)} macro events from {path}")
    return events
