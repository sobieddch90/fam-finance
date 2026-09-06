"""DuckDB persistence layer for Fam-Finance."""

from fam_finance.writers.base import BaseWriter, WriteMode
from fam_finance.writers.duckdb import DuckDBWriter

__all__ = ["BaseWriter", "WriteMode", "DuckDBWriter"]
