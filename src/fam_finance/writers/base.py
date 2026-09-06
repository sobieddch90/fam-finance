"""Base writer abstraction for DuckDB persistence."""

from abc import ABC, abstractmethod
from enum import Enum

import duckdb
import pandas as pd

from fam_finance.contracts import DataContract


class WriteMode(Enum):
    """Write mode for DuckDB persistence."""

    REPLACE = "REPLACE"
    UPSERT = "UPSERT"


class BaseWriter(ABC):
    """
    Base writer abstraction for persisting DataFrames to DuckDB.

    Writers are responsible for persisting validated DataFrames to DuckDB tables.
    They handle table creation, write mode semantics, and transaction safety.
    """

    @abstractmethod
    def write(
        self,
        connection: duckdb.DuckDBPyConnection,
        df: pd.DataFrame,
        table_name: str,
        contract: DataContract,
        mode: WriteMode,
    ) -> None:
        """
        Write a DataFrame to a DuckDB table.

        Args:
            connection: Active DuckDB connection.
            df: DataFrame to persist.
            table_name: Fully qualified destination table name.
            contract: Data contract defining the schema.
            mode: Write mode (REPLACE or UPSERT).

        Raises:
            ValueError: If mode or parameters are invalid.
            Exception: If write operation fails.
        """
        pass
