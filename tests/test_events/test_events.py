"""Tests for events system."""

from datetime import date

import yaml

from src.events.earnings import load_earnings_from_yaml
from src.events.macro import load_macro_events
from src.events.models import EventType, MarketEvent
from src.events.store import EventStore


class TestMarketEvent:
    def test_macro_event(self):
        event = MarketEvent(event_type=EventType.FOMC, event_date=date(2025, 3, 19))
        assert event.is_macro

    def test_non_macro_event(self):
        event = MarketEvent(
            event_type=EventType.EARNINGS,
            event_date=date(2025, 1, 30),
            symbol="AAPL",
        )
        assert not event.is_macro


class TestEventStore:
    def test_insert_and_query(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        event = MarketEvent(
            event_type=EventType.FOMC,
            event_date=date(2025, 3, 19),
            description="FOMC Meeting",
        )
        store.insert(event)

        events = store.get_events_on_date(date(2025, 3, 19))
        assert len(events) == 1
        assert events[0].event_type == EventType.FOMC
        store.close()

    def test_insert_many(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        events = [
            MarketEvent(event_type=EventType.FOMC, event_date=date(2025, 3, 19)),
            MarketEvent(event_type=EventType.CPI, event_date=date(2025, 3, 12)),
            MarketEvent(event_type=EventType.NFP, event_date=date(2025, 3, 7)),
        ]
        store.insert_many(events)
        assert store.count() == 3
        store.close()

    def test_idempotent_insert(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        event = MarketEvent(event_type=EventType.FOMC, event_date=date(2025, 3, 19))
        store.insert(event)
        store.insert(event)  # duplicate
        assert store.count() == 1
        store.close()

    def test_get_events_for_symbol(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        store.insert_many([
            MarketEvent(event_type=EventType.EARNINGS, event_date=date(2025, 1, 30), symbol="AAPL"),
            MarketEvent(event_type=EventType.EARNINGS, event_date=date(2025, 4, 24), symbol="AAPL"),
            MarketEvent(event_type=EventType.EARNINGS, event_date=date(2025, 1, 29), symbol="MSFT"),
        ])

        aapl_events = store.get_events_for_symbol("AAPL")
        assert len(aapl_events) == 2
        assert all(e.symbol == "AAPL" for e in aapl_events)
        store.close()

    def test_get_events_in_range(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        store.insert_many([
            MarketEvent(event_type=EventType.FOMC, event_date=date(2025, 1, 29)),
            MarketEvent(event_type=EventType.FOMC, event_date=date(2025, 3, 19)),
            MarketEvent(event_type=EventType.CPI, event_date=date(2025, 2, 12)),
        ])

        events = store.get_events_in_range(date(2025, 2, 1), date(2025, 3, 31))
        assert len(events) == 2

        fomc_only = store.get_events_in_range(
            date(2025, 1, 1), date(2025, 12, 31), EventType.FOMC
        )
        assert len(fomc_only) == 2
        store.close()

    def test_empty_query(self, tmp_path):
        store = EventStore(str(tmp_path / "test.db"))
        events = store.get_events_on_date(date(2099, 1, 1))
        assert len(events) == 0
        store.close()


class TestLoadMacroEvents:
    def test_load_from_yaml(self, tmp_path):
        data = {
            "fomc_dates": ["2025-01-29", "2025-03-19"],
            "cpi_dates": ["2025-01-15"],
            "nfp_dates": ["2025-01-10"],
        }
        with open(tmp_path / "events_calendar.yaml", "w") as f:
            yaml.dump(data, f)

        events = load_macro_events(tmp_path)
        assert len(events) == 4

        fomc_events = [e for e in events if e.event_type == EventType.FOMC]
        assert len(fomc_events) == 2


class TestLoadEarnings:
    def test_load_from_yaml(self, tmp_path):
        data = {"AAPL": ["2025-01-30", "2025-04-24"], "MSFT": ["2025-01-29"]}
        path = tmp_path / "earnings.yaml"
        with open(path, "w") as f:
            yaml.dump(data, f)

        events = load_earnings_from_yaml(path)
        assert len(events) == 3
        assert all(e.event_type == EventType.EARNINGS for e in events)

    def test_missing_file(self, tmp_path):
        events = load_earnings_from_yaml(tmp_path / "nonexistent.yaml")
        assert len(events) == 0
