"""Configuration for the Fam-Finance project."""

from pathlib import Path

from fam_finance.path_utils import get_project_root


def get_database_path() -> Path:
    """
    Get the absolute path to the DuckDB database file.

    The database is located at: data/database/fam_finance.duckdb

    Returns:
        Path: Absolute path to the DuckDB database file.
    """
    project_root = get_project_root()
    return project_root / "data" / "database" / "fam_finance.duckdb"
