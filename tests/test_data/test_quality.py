"""Tests for data quality checks."""

import pandas as pd

from src.data.quality import check_duplicates, filter_regular_hours, validate


def _make_rth_bars(n: int = 5) -> pd.DataFrame:
    """Create bars within regular trading hours."""
    idx = pd.date_range("2025-06-02 09:30", periods=n, freq="1min", tz="US/Eastern")
    return pd.DataFrame(
        {"open": [100] * n, "high": [101] * n, "low": [99] * n, "close": [100] * n, "volume": [1000] * n},
        index=idx,
    )


class TestFilterRegularHours:
    def test_keeps_rth_bars(self):
        df = _make_rth_bars(10)
        filtered = filter_regular_hours(df)
        assert len(filtered) == 10

    def test_removes_premarket(self):
        idx = pd.date_range("2025-06-02 08:00", periods=5, freq="1min", tz="US/Eastern")
        df = pd.DataFrame({"open": [100] * 5, "high": [101] * 5, "low": [99] * 5, "close": [100] * 5, "volume": [1000] * 5}, index=idx)
        filtered = filter_regular_hours(df)
        assert len(filtered) == 0

    def test_removes_afterhours(self):
        idx = pd.date_range("2025-06-02 16:01", periods=5, freq="1min", tz="US/Eastern")
        df = pd.DataFrame({"open": [100] * 5, "high": [101] * 5, "low": [99] * 5, "close": [100] * 5, "volume": [1000] * 5}, index=idx)
        filtered = filter_regular_hours(df)
        assert len(filtered) == 0

    def test_empty_df(self):
        df = pd.DataFrame()
        filtered = filter_regular_hours(df)
        assert filtered.empty


class TestCheckDuplicates:
    def test_no_duplicates(self):
        df = _make_rth_bars()
        assert check_duplicates(df) == 0

    def test_with_duplicates(self):
        df = _make_rth_bars()
        df_dup = pd.concat([df, df.iloc[:2]])
        assert check_duplicates(df_dup) == 2


class TestValidate:
    def test_clean_data(self):
        df = _make_rth_bars(10)
        report = validate(df, "AAPL", "1Min")
        assert report.total_bars == 10
        assert report.duplicate_count == 0
        assert report.symbol == "AAPL"

    def test_empty_data(self):
        report = validate(pd.DataFrame(), "AAPL", "1Min")
        assert not report.is_clean
        assert "No data" in report.issues
