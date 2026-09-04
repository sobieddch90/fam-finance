"""Unit tests for conversion utilities."""

from datetime import date, datetime
from decimal import Decimal

import pandas as pd
import pytest

from fam_finance.conversion import convert_value, is_missing, to_decimal, to_timestamp


class TestIsMissing:
    """Tests for is_missing function."""

    def test_is_missing_with_none(self):
        """None is considered missing."""
        assert is_missing(None) is True

    def test_is_missing_with_empty_string(self):
        """Empty string is considered missing."""
        assert is_missing("") is True

    def test_is_missing_with_whitespace(self):
        """Whitespace-only string is considered missing."""
        assert is_missing("   ") is True
        assert is_missing("\t") is True
        assert is_missing("\n") is True

    def test_is_missing_with_pandas_na(self):
        """Pandas NA/NaN values are considered missing."""
        assert is_missing(pd.NA) is True
        assert is_missing(pd.NaT) is True
        import numpy as np
        assert is_missing(np.nan) is True

    def test_is_missing_with_valid_values(self):
        """Valid values are not missing."""
        assert is_missing("text") is False
        assert is_missing(0) is False
        assert is_missing(123) is False
        assert is_missing(123.45) is False
        assert is_missing(Decimal("10.00")) is False
        assert is_missing(datetime(2026, 1, 1)) is False


class TestToTimestamp:
    """Tests for to_timestamp function."""

    def test_to_timestamp_with_none(self):
        """None returns None."""
        assert to_timestamp(None) is None

    def test_to_timestamp_with_empty_string(self):
        """Empty string returns None."""
        assert to_timestamp("") is None
        assert to_timestamp("   ") is None

    def test_to_timestamp_with_datetime(self):
        """Datetime objects are normalized."""
        dt = datetime(2026, 7, 15, 10, 30, 45, 123456)
        result = to_timestamp(dt)
        assert result == datetime(2026, 7, 15, 10, 30, 45)
        assert result.microsecond == 0

    def test_to_timestamp_with_date(self):
        """Date objects are converted to datetime at midnight."""
        d = date(2026, 7, 15)
        result = to_timestamp(d)
        assert result == datetime(2026, 7, 15, 0, 0, 0)

    def test_to_timestamp_with_pandas_timestamp(self):
        """Pandas Timestamp objects are converted."""
        ts = pd.Timestamp("2026-07-15 10:30:45.123456")
        result = to_timestamp(ts)
        assert result == datetime(2026, 7, 15, 10, 30, 45)
        assert result.microsecond == 0

    def test_to_timestamp_with_pandas_nat(self):
        """Pandas NaT returns None."""
        assert to_timestamp(pd.NaT) is None

    def test_to_timestamp_with_string_and_format(self):
        """String with explicit format is parsed correctly."""
        result = to_timestamp("15/07/2026", date_format="%d/%m/%Y")
        assert result == datetime(2026, 7, 15, 0, 0, 0)

    def test_to_timestamp_with_string_no_format(self):
        """String without format uses pandas inference."""
        result = to_timestamp("2026-07-15")
        assert result == datetime(2026, 7, 15, 0, 0, 0)

    def test_to_timestamp_with_invalid_format(self):
        """Invalid format raises ValueError."""
        with pytest.raises(ValueError, match="Could not parse timestamp"):
            to_timestamp("15/07/2026", date_format="%Y-%m-%d")


class TestToDecimal:
    """Tests for to_decimal function."""

    def test_to_decimal_with_integer(self):
        """Integer is converted to Decimal."""
        result = to_decimal(100)
        assert result == Decimal("100.00")
        assert isinstance(result, Decimal)

    def test_to_decimal_with_float(self):
        """Float is converted to Decimal."""
        result = to_decimal(123.456)
        assert result == Decimal("123.46")  # Rounded to 2 decimals

    def test_to_decimal_with_string(self):
        """String is converted to Decimal."""
        result = to_decimal("123.45")
        assert result == Decimal("123.45")

    def test_to_decimal_with_decimal_input(self):
        """Decimal input is quantized."""
        result = to_decimal(Decimal("123.456"))
        assert result == Decimal("123.46")

    def test_to_decimal_default_scale(self):
        """Default scale is 2 decimal places."""
        result = to_decimal("123.456")
        assert result == Decimal("123.46")

    def test_to_decimal_custom_scale(self):
        """Custom scale is respected."""
        result = to_decimal("123.456789", scale=4)
        assert result == Decimal("123.4568")

    def test_to_decimal_scale_zero(self):
        """Scale of 0 rounds to integer."""
        result = to_decimal("123.456", scale=0)
        assert result == Decimal("123")

    def test_to_decimal_negative_value(self):
        """Negative values are handled correctly."""
        result = to_decimal("-123.45")
        assert result == Decimal("-123.45")

    def test_to_decimal_with_invalid_value(self):
        """Invalid value raises ValueError."""
        with pytest.raises(ValueError, match="Could not parse decimal"):
            to_decimal("not a number")


class TestConvertValue:
    """Tests for convert_value function."""

    def test_convert_value_with_none(self):
        """None returns None regardless of data type."""
        col_def = {"data_type": "string"}
        assert convert_value(None, col_def) is None

    def test_convert_value_timestamp(self):
        """Timestamp conversion uses date format."""
        col_def = {
            "data_type": "timestamp",
            "date_format": "%d/%m/%Y",
        }
        result = convert_value("15/07/2026", col_def)
        assert result == datetime(2026, 7, 15, 0, 0, 0)

    def test_convert_value_timestamp_without_format(self):
        """Timestamp conversion without format uses pandas inference."""
        col_def = {"data_type": "timestamp"}
        result = convert_value("2026-07-15", col_def)
        assert result == datetime(2026, 7, 15, 0, 0, 0)

    def test_convert_value_decimal_default_scale(self):
        """Decimal conversion uses default scale."""
        col_def = {"data_type": "decimal"}
        result = convert_value("123.456", col_def)
        assert result == Decimal("123.46")

    def test_convert_value_decimal_custom_scale(self):
        """Decimal conversion uses specified scale."""
        col_def = {"data_type": "decimal", "scale": 3}
        result = convert_value("123.4567", col_def)
        assert result == Decimal("123.457")

    def test_convert_value_string(self):
        """String conversion preserves value."""
        col_def = {"data_type": "string"}
        result = convert_value("test value", col_def)
        assert result == "test value"

    def test_convert_value_string_from_non_string(self):
        """Non-string values are converted to string."""
        col_def = {"data_type": "string"}
        result = convert_value(123, col_def)
        assert result == "123"

    def test_convert_value_no_data_type(self):
        """Missing data_type returns value as-is."""
        col_def = {}
        result = convert_value("test", col_def)
        assert result == "test"
