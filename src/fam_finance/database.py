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

    Returns:
        duckdb.DuckDBPyConnection: An active DuckDB connection.
    """
    if database_path is None:
        database_path = get_database_path()

    # Ensure the database directory exists
    init_database(database_path)

    # Open or create the database
    connection = duckdb.connect(str(database_path))

    return connection
