"""Event models for market events calendar."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class EventType(StrEnum):
    EARNINGS = "EARNINGS"
    FOMC = "FOMC"
    CPI = "CPI"
    NFP = "NFP"
    EX_DIVIDEND = "EX_DIVIDEND"
    SPLIT = "SPLIT"
    OTHER = "OTHER"


@dataclass
class MarketEvent:
    event_type: EventType
    event_date: date
    symbol: str | None = None
    description: str = ""

    @property
    def is_macro(self) -> bool:
        return self.event_type in (EventType.FOMC, EventType.CPI, EventType.NFP)
