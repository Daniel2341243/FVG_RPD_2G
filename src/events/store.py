"""SQLite storage for market events."""

from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from loguru import logger

from src.events.models import EventType, MarketEvent


class EventStore:
    """SQLite-backed event storage with idempotent inserts."""

    def __init__(self, db_path: str = "data/events.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._create_tables()

    def _create_tables(self) -> None:
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_type TEXT NOT NULL,
                event_date TEXT NOT NULL,
                symbol TEXT,
                description TEXT DEFAULT '',
                PRIMARY KEY (event_type, event_date, symbol)
            )
        """)
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_event_date ON events (event_date)"
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_symbol_date ON events (symbol, event_date)"
        )
        self._conn.commit()

    def insert(self, event: MarketEvent) -> None:
        """Insert or replace an event."""
        self._conn.execute(
            "INSERT OR REPLACE INTO events (event_type, event_date, symbol, description) "
            "VALUES (?, ?, ?, ?)",
            (
                event.event_type.value,
                event.event_date.isoformat(),
                event.symbol or "",
                event.description,
            ),
        )
        self._conn.commit()

    def insert_many(self, events: list[MarketEvent]) -> None:
        """Batch insert events."""
        self._conn.executemany(
            "INSERT OR REPLACE INTO events (event_type, event_date, symbol, description) "
            "VALUES (?, ?, ?, ?)",
            [
                (e.event_type.value, e.event_date.isoformat(), e.symbol or "", e.description)
                for e in events
            ],
        )
        self._conn.commit()
        logger.info(f"Inserted {len(events)} events")

    def get_events_on_date(self, dt: date) -> list[MarketEvent]:
        """Get all events on a specific date."""
        cursor = self._conn.execute(
            "SELECT event_type, event_date, symbol, description FROM events WHERE event_date = ?",
            (dt.isoformat(),),
        )
        return [self._row_to_event(row) for row in cursor.fetchall()]

    def get_events_for_symbol(
        self, symbol: str, start: date | None = None, end: date | None = None
    ) -> list[MarketEvent]:
        """Get events for a specific symbol within optional date range."""
        query = "SELECT event_type, event_date, symbol, description FROM events WHERE symbol = ?"
        params: list = [symbol]

        if start:
            query += " AND event_date >= ?"
            params.append(start.isoformat())
        if end:
            query += " AND event_date <= ?"
            params.append(end.isoformat())

        query += " ORDER BY event_date"
        cursor = self._conn.execute(query, params)
        return [self._row_to_event(row) for row in cursor.fetchall()]

    def get_events_in_range(
        self, start: date, end: date, event_type: EventType | None = None
    ) -> list[MarketEvent]:
        """Get all events in a date range, optionally filtered by type."""
        query = (
            "SELECT event_type, event_date, symbol, description "
            "FROM events WHERE event_date >= ? AND event_date <= ?"
        )
        params: list = [start.isoformat(), end.isoformat()]

        if event_type:
            query += " AND event_type = ?"
            params.append(event_type.value)

        query += " ORDER BY event_date"
        cursor = self._conn.execute(query, params)
        return [self._row_to_event(row) for row in cursor.fetchall()]

    def count(self) -> int:
        cursor = self._conn.execute("SELECT COUNT(*) FROM events")
        return int(cursor.fetchone()[0])

    def close(self) -> None:
        self._conn.close()

    @staticmethod
    def _row_to_event(row: tuple) -> MarketEvent:
        return MarketEvent(
            event_type=EventType(row[0]),
            event_date=date.fromisoformat(row[1]),
            symbol=row[2] if row[2] else None,
            description=row[3],
        )
