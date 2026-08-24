import sys

import duckdb

import fam_finance


def test_package_import():
    """The fam_finance package can be imported."""
    assert fam_finance.__file__ is not None


def test_python_version():
    """The project runs on a supported Python version."""
    assert sys.version_info >= (3, 11)
    assert sys.version_info < (3, 13)


def test_duckdb_connection():
    """DuckDB can be imported and a connection can be created."""
    connection = duckdb.connect(":memory:")
    result = connection.execute("SELECT 1").fetchone()
    connection.close()

    assert result == (1,)
