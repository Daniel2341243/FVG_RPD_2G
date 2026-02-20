"""Time and market calendar utilities."""

from __future__ import annotations

from datetime import date, datetime, time

import exchange_calendars as xcals
import pandas as pd

from src.utils.constants import ET_TIMEZONE, MARKET_CLOSE, MARKET_OPEN, NYSE_CALENDAR

_calendar_cache: xcals.ExchangeCalendar | None = None


def get_nyse_calendar() -> xcals.ExchangeCalendar:
    """Get cached NYSE exchange calendar."""
    global _calendar_cache
    if _calendar_cache is None:
        _calendar_cache = xcals.get_calendar(NYSE_CALENDAR)
    return _calendar_cache


def is_trading_day(dt: date) -> bool:
    """Check if a date is a NYSE trading day."""
    cal = get_nyse_calendar()
    ts = pd.Timestamp(dt)
    return bool(cal.is_session(ts))


def is_regular_trading_hours(dt: datetime) -> bool:
    """Check if a datetime falls within regular trading hours (9:30-16:00 ET)."""
    if dt.tzinfo is None:
        et_dt = pd.Timestamp(dt, tz=ET_TIMEZONE)
    else:
        et_dt = pd.Timestamp(dt).tz_convert(ET_TIMEZONE)

    t = et_dt.time()
    return MARKET_OPEN <= t < MARKET_CLOSE


def to_eastern(dt: datetime | pd.Timestamp) -> pd.Timestamp:
    """Convert a datetime to US/Eastern timezone."""
    ts = pd.Timestamp(dt)
    if ts.tzinfo is None:
        return ts.tz_localize(ET_TIMEZONE)
    return ts.tz_convert(ET_TIMEZONE)


def get_trading_days(start: date, end: date) -> list[date]:
    """Get list of NYSE trading days between start and end (inclusive)."""
    cal = get_nyse_calendar()
    sessions = cal.sessions_in_range(pd.Timestamp(start), pd.Timestamp(end))
    return [s.date() for s in sessions]


def market_open_time() -> time:
    return MARKET_OPEN


def market_close_time() -> time:
    return MARKET_CLOSE
