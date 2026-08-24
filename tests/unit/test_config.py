"""Unit tests for configuration."""

from pathlib import Path

from fam_finance.config import get_database_path


def test_get_database_path_structure():
    """The database path ends with data/database/fam_finance.duckdb."""
    db_path = get_database_path()

    # Verify the path structure
    assert db_path.name == "fam_finance.duckdb"
    assert db_path.parent.name == "database"
    assert db_path.parent.parent.name == "data"


def test_get_database_path_is_absolute():
    """The database path is absolute."""
    db_path = get_database_path()

    assert db_path.is_absolute()


def test_get_database_path_returns_path():
    """get_database_path returns a Path object."""
    db_path = get_database_path()

    assert isinstance(db_path, Path)
