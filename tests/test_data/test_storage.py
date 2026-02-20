"""Tests for Parquet storage."""

import pandas as pd

from src.data.storage import ParquetStorage


def _make_bars(n: int = 5, start: str = "2025-06-01 09:30", freq: str = "1min") -> pd.DataFrame:
    idx = pd.date_range(start, periods=n, freq=freq, tz="US/Eastern")
    return pd.DataFrame(
        {
            "open": range(100, 100 + n),
            "high": range(101, 101 + n),
            "low": range(99, 99 + n),
            "close": range(100, 100 + n),
            "volume": [1000] * n,
        },
        index=idx,
    )


class TestParquetStorage:
    def test_save_and_load(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        df = _make_bars()
        storage.save("AAPL", "1Min", df)

        loaded = storage.load("AAPL", "1Min")
        assert len(loaded) == len(df)
        assert list(loaded.columns) == list(df.columns)

    def test_upsert_dedup(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        df1 = _make_bars(5, "2025-06-01 09:30")
        storage.save("AAPL", "1Min", df1)

        df2 = _make_bars(5, "2025-06-01 09:33")
        storage.save("AAPL", "1Min", df2)

        loaded = storage.load("AAPL", "1Min")
        assert len(loaded) == 8  # 5 + 5 - 2 overlapping

    def test_load_nonexistent(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        df = storage.load("FAKE", "1Min")
        assert df.empty

    def test_exists(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        assert not storage.exists("AAPL", "1Min")
        storage.save("AAPL", "1Min", _make_bars())
        assert storage.exists("AAPL", "1Min")

    def test_get_date_range(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        assert storage.get_date_range("AAPL", "1Min") is None

        df = _make_bars()
        storage.save("AAPL", "1Min", df)
        result = storage.get_date_range("AAPL", "1Min")
        assert result is not None
        assert result[0] == df.index.min()
        assert result[1] == df.index.max()

    def test_load_with_date_filter(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        df = _make_bars(100, "2025-06-01 09:30")
        storage.save("AAPL", "1Min", df)

        from datetime import date
        loaded = storage.load("AAPL", "1Min", start=date(2025, 6, 1))
        assert len(loaded) > 0

    def test_save_empty_df(self, tmp_path):
        storage = ParquetStorage(str(tmp_path))
        storage.save("AAPL", "1Min", pd.DataFrame())
        assert not storage.exists("AAPL", "1Min")
