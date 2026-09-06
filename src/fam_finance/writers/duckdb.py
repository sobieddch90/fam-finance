"""DuckDB writer implementation."""

import duckdb
import pandas as pd

from fam_finance.contracts import DataContract
from fam_finance.database_schema import build_create_table_sql
from fam_finance.writers.base import BaseWriter, WriteMode


class DuckDBWriter(BaseWriter):
    """
    DuckDB writer for persisting DataFrames to DuckDB tables.

    Supports two write modes:
    - REPLACE: Drop and recreate table with new data (for managed inputs)
    - UPSERT: Merge incoming records by transaction_id (for canonical transactions)
    """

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
        if mode == WriteMode.REPLACE:
            self._write_replace(connection, df, table_name, contract)
        elif mode == WriteMode.UPSERT:
            self._write_upsert(connection, df, table_name, contract)
        else:
            raise ValueError(f"Unsupported write mode: {mode}")

    def _write_replace(
        self,
        connection: duckdb.DuckDBPyConnection,
        df: pd.DataFrame,
        table_name: str,
        contract: DataContract,
    ) -> None:
        """
        Replace table contents with new DataFrame.

        Executes atomically:
        1. BEGIN TRANSACTION
        2. DROP TABLE IF EXISTS
        3. CREATE TABLE
        4. INSERT DataFrame
        5. COMMIT

        On failure, ROLLBACK ensures no partial state.

        Args:
            connection: Active DuckDB connection.
            df: DataFrame to persist.
            table_name: Fully qualified destination table name.
            contract: Data contract defining the schema.
        """
        try:
            connection.execute("BEGIN TRANSACTION")

            # Drop existing table
            connection.execute(f"DROP TABLE IF EXISTS {table_name}")

            # Create table from contract
            create_sql = build_create_table_sql(contract, table_name)
            connection.execute(create_sql)

            # Insert DataFrame using DuckDB's DataFrame integration
            # This safely handles all data types without manual SQL construction
            connection.execute(
                f"INSERT INTO {table_name} SELECT * FROM df"
            )

            connection.execute("COMMIT")

        except Exception as e:
            connection.execute("ROLLBACK")
            raise Exception(
                f"Failed to REPLACE table {table_name}: {str(e)}"
            ) from e

    def _write_upsert(
        self,
        connection: duckdb.DuckDBPyConnection,
        df: pd.DataFrame,
        table_name: str,
        contract: DataContract,
    ) -> None:
        """
        Upsert DataFrame records by transaction_id.

        If table does not exist:
        1. CREATE TABLE
        2. INSERT DataFrame

        If table exists:
        1. MERGE incoming records by transaction_id
        2. UPDATE matched records
        3. INSERT new records

        Executes within a transaction for safety.

        Args:
            connection: Active DuckDB connection.
            df: DataFrame to persist.
            table_name: Fully qualified destination table name.
            contract: Data contract defining the schema.
        """
        try:
            connection.execute("BEGIN TRANSACTION")

            # Check if table exists
            table_exists = self._table_exists(connection, table_name)

            if not table_exists:
                # First load: create table and insert
                # Use transaction_id as PRIMARY KEY for UPSERT semantics
                create_sql = build_create_table_sql(
                    contract, table_name, primary_key="transaction_id"
                )
                connection.execute(create_sql)

                connection.execute(
                    f"INSERT INTO {table_name} SELECT * FROM df"
                )
            else:
                # Subsequent loads: merge by transaction_id
                self._merge_transactions(connection, df, table_name, contract)

            connection.execute("COMMIT")

        except Exception as e:
            connection.execute("ROLLBACK")
            raise Exception(
                f"Failed to UPSERT into table {table_name}: {str(e)}"
            ) from e

    def _table_exists(
        self,
        connection: duckdb.DuckDBPyConnection,
        table_name: str,
    ) -> bool:
        """
        Check if a table exists in the database.

        Args:
            connection: Active DuckDB connection.
            table_name: Fully qualified table name (e.g., "raw.transactions").

        Returns:
            True if table exists, False otherwise.
        """
        # Split schema.table if present
        parts = table_name.split(".")
        if len(parts) == 2:
            schema_name, table_only = parts
        else:
            schema_name = "main"
            table_only = parts[0]

        result = connection.execute(
            """
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = ? 
            AND table_name = ?
            """,
            [schema_name, table_only],
        ).fetchone()

        return result[0] > 0 if result else False

    def _merge_transactions(
        self,
        connection: duckdb.DuckDBPyConnection,
        df: pd.DataFrame,
        table_name: str,
        contract: DataContract,
    ) -> None:
        """
        Merge DataFrame into existing transactions table by transaction_id.

        Uses DuckDB's INSERT OR REPLACE for upsert semantics.

        Args:
            connection: Active DuckDB connection.
            df: DataFrame with transactions to merge.
            table_name: Fully qualified destination table name.
            contract: Data contract defining the schema.
        """
        # Get all column names from the contract
        column_names = []
        for column in contract.all_columns:
            column_name = column.get("name", column.get("canonical_name"))
            if column_name:
                column_names.append(column_name)

        columns_list = ", ".join(column_names)

        # DuckDB's INSERT OR REPLACE provides upsert semantics
        # It uses the PRIMARY KEY (transaction_id) for conflict detection
        merge_sql = f"""
            INSERT OR REPLACE INTO {table_name} ({columns_list})
            SELECT {columns_list} FROM df
        """

        connection.execute(merge_sql)
