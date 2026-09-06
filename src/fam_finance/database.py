"""Database initialization and connection management for Fam-Finance."""

from pathlib import Path

import duckdb

from fam_finance.config import get_database_path


def init_database(database_path: Path | None = None) -> None:
    """
    Initialize the database infrastructure.

    Creates the database directory if it does not exist.

    Args:
        database_path: Optional path to the database file.
                      If None, uses the default path from configuration.
    """
    if database_path is None:
        database_path = get_database_path()

    # Create parent directory if it doesn't exist
    database_path.parent.mkdir(parents=True, exist_ok=True)


def get_connection(database_path: Path | None = None) -> duckdb.DuckDBPyConnection:
    """
    Get a connection to the DuckDB database.

    Creates the database file if it does not exist.
    The caller is responsible for closing the connection when finished.

    Args:
        database_path: Optional path to the database file.
                      If None, uses the default path from configuration.
                      Can also be a string (e.g., ":memory:" for in-memory database).

    Returns:
        duckdb.DuckDBPyConnection: An active DuckDB connection.
    """
    if database_path is None:
        database_path = get_database_path()

    # Ensure the database directory exists (skip for special paths like :memory:)
    if isinstance(database_path, Path):
        init_database(database_path)
        connection = duckdb.connect(str(database_path))
    else:
        # Handle string paths (e.g., :memory:)
        connection = duckdb.connect(database_path)

    # Initialize database schemas
    _init_schemas(connection)

    return connection


def _init_schemas(connection: duckdb.DuckDBPyConnection) -> None:
    """
    Initialize database schemas.

    Creates the required schemas if they do not exist.
    This operation is idempotent.

    Args:
        connection: Active DuckDB connection.
    """
    connection.execute("CREATE SCHEMA IF NOT EXISTS raw")
    connection.execute("CREATE SCHEMA IF NOT EXISTS metadata")
