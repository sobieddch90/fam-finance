"""Reusable value conversion helpers for contracts and canonicalization."""

from __future__ import annotations

from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Any

import pandas as pd

DEFAULT_DECIMAL_SCALE = 2


def is_missing(value: Any) -> bool:
    """Return True for None, pandas/NA nulls, and blank strings."""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except (ValueError, TypeError):
        pass
    return isinstance(value, str) and value.strip() == ""


def to_timestamp(value: Any, date_format: str | None = None) -> datetime | None:
    """
    Convert a value to a naive datetime with microseconds stripped.

    date-only values become midnight. Strings use `date_format` when provided.
    """
    if is_missing(value):
        return None
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        return value.to_pydatetime().replace(microsecond=0)
    if isinstance(value, datetime):
        return value.replace(microsecond=0)
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time())

    text = str(value).strip()
    if not text:
        return None

    if date_format:
        try:
            return datetime.strptime(text, date_format)
        except ValueError as exc:
            raise ValueError(
                f"Could not parse timestamp {text!r} with format {date_format!r}"
            ) from exc

    parsed = pd.to_datetime(text, errors="raise")
    return parsed.to_pydatetime().replace(microsecond=0)


def to_decimal(value: Any, scale: int = DEFAULT_DECIMAL_SCALE) -> Decimal:
    """Convert a value to Decimal quantized to `scale` decimal places."""
    quantum = Decimal("1").scaleb(-scale)
    if isinstance(value, Decimal):
        return value.quantize(quantum, rounding=ROUND_HALF_EVEN)
    try:
        return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_EVEN)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Could not parse decimal amount {value!r}") from exc


def convert_value(value: Any, column_def: dict[str, Any]) -> Any:
    """Convert `value` using a contract column definition's type metadata."""
    if is_missing(value):
        return None

    data_type = column_def.get("data_type")
    if data_type == "timestamp":
        return to_timestamp(value, column_def.get("date_format"))
    if data_type == "decimal":
        scale = column_def.get("scale", DEFAULT_DECIMAL_SCALE)
        return to_decimal(value, scale=int(scale))
    if data_type == "string":
        return value if isinstance(value, str) else str(value)
    return value
