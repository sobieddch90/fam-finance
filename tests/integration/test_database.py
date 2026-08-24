"""Integration tests for database initialization and connection."""

from fam_finance.database import get_connection, init_database


def test_init_database_creates_directory(tmp_path):
    """init_database creates the database directory."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    # Directory should not exist yet
    assert not test_db_path.parent.exists()

    # Initialize database infrastructure
    init_database(test_db_path)

    # Directory should now exist
    assert test_db_path.parent.exists()
    assert test_db_path.parent.is_dir()


def test_get_connection_creates_database_file(tmp_path):
    """get_connection creates the database file."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    # Database file should not exist yet
    assert not test_db_path.exists()

    # Get connection (should create the database)
    conn = get_connection(test_db_path)
    conn.close()

    # Database file should now exist
    assert test_db_path.exists()
    assert test_db_path.is_file()


def test_connection_can_execute_query(tmp_path):
    """The returned connection is functional."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    conn = get_connection(test_db_path)

    try:
        result = conn.execute("SELECT 1 AS test_value").fetchone()
        assert result == (1,)
    finally:
        conn.close()


def test_connection_reuse_opens_existing_database(tmp_path):
    """Opening a connection to an existing database succeeds."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    # Create database with first connection
    conn1 = get_connection(test_db_path)
    conn1.execute("CREATE TABLE test_table (id INTEGER)")
    conn1.close()

    # Open existing database with second connection
    conn2 = get_connection(test_db_path)

    try:
        # Verify the table exists
        result = conn2.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'test_table'"
        ).fetchone()
        assert result == (1,)
    finally:
        conn2.close()


def test_init_database_with_existing_directory(tmp_path):
    """init_database succeeds when the directory already exists."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    # Create the directory manually
    test_db_path.parent.mkdir(parents=True, exist_ok=True)
    assert test_db_path.parent.exists()

    # init_database should succeed without error
    init_database(test_db_path)

    assert test_db_path.parent.exists()


def test_get_connection_returns_duckdb_connection(tmp_path):
    """get_connection returns a DuckDB connection object."""
    test_db_path = tmp_path / "test_data" / "database" / "test.duckdb"

    conn = get_connection(test_db_path)

    try:
        # Verify it's a DuckDB connection by checking it has expected methods
        assert hasattr(conn, "execute")
        assert hasattr(conn, "close")
        assert callable(conn.execute)
        assert callable(conn.close)
    finally:
        conn.close()
