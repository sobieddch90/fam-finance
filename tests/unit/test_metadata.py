"""Unit tests for ingestion run metadata management."""

from datetime import datetime

import duckdb
import pytest

from fam_finance.metadata import (
    complete_ingestion_run,
    create_ingestion_runs_table,
    fail_ingestion_run,
    start_ingestion_run,
)


@pytest.fixture
def in_memory_connection():
    """Create an in-memory DuckDB connection for testing."""
    conn = duckdb.connect(":memory:")
    # Create metadata schema
    conn.execute("CREATE SCHEMA IF NOT EXISTS metadata")
    yield conn
    conn.close()


class TestIngestionRunsTableCreation:
    """Tests for ingestion_runs table creation."""

    def test_create_ingestion_runs_table(self, in_memory_connection):
        """Table is created successfully."""
        create_ingestion_runs_table(in_memory_connection)

        # Verify table exists
        result = in_memory_connection.execute(
            """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'metadata' 
            AND table_name = 'ingestion_runs'
            """
        ).fetchone()

        assert result is not None
        assert result[0] == "ingestion_runs"

    def test_table_creation_is_idempotent(self, in_memory_connection):
        """Creating table multiple times does not fail."""
        create_ingestion_runs_table(in_memory_connection)
        create_ingestion_runs_table(in_memory_connection)
        create_ingestion_runs_table(in_memory_connection)

        # Should succeed without error
        result = in_memory_connection.execute(
            "SELECT COUNT(*) FROM metadata.ingestion_runs"
        ).fetchone()

        assert result[0] == 0

    def test_table_has_expected_columns(self, in_memory_connection):
        """Table has all required columns with correct types."""
        create_ingestion_runs_table(in_memory_connection)

        columns = in_memory_connection.execute(
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'metadata' 
            AND table_name = 'ingestion_runs'
            ORDER BY ordinal_position
            """
        ).fetchall()

        column_names = [col[0] for col in columns]
        expected_columns = [
            "run_id",
            "dataset_id",
            "dataset_type",
            "source",
            "file_path",
            "started_at",
            "completed_at",
            "status",
            "records_read",
            "records_loaded",
            "error_message",
        ]

        assert column_names == expected_columns

        # Verify nullable columns
        nullable_columns = {col[0] for col in columns if col[2] == "YES"}
        assert "completed_at" in nullable_columns
        assert "error_message" in nullable_columns


class TestStartIngestionRun:
    """Tests for starting ingestion runs."""

    def test_start_ingestion_run_creates_running_record(self, in_memory_connection):
        """Starting a run creates a RUNNING record."""
        create_ingestion_runs_table(in_memory_connection)

        started_at = datetime(2026, 9, 1, 10, 0, 0)
        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-001",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=started_at,
        )

        result = in_memory_connection.execute(
            "SELECT * FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-001"],
        ).fetchone()

        assert result is not None
        assert result[0] == "test-run-001"  # run_id
        assert result[1] == "bbva"  # dataset_id
        assert result[2] == "raw_transactions"  # dataset_type
        assert result[3] == "BBVA"  # source
        assert result[4] == "/data/raw/2026-09/bbva.xlsx"  # file_path
        assert result[5] == started_at  # started_at
        assert result[6] is None  # completed_at
        assert result[7] == "RUNNING"  # status
        assert result[8] == 0  # records_read
        assert result[9] == 0  # records_loaded
        assert result[10] is None  # error_message

    def test_default_counters_are_zero(self, in_memory_connection):
        """Default record counters are 0."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-002",
            dataset_id="revolut",
            dataset_type="raw_transactions",
            source="Revolut",
            file_path="/data/raw/2026-09/revolut.csv",
            started_at=datetime.now(),
        )

        result = in_memory_connection.execute(
            "SELECT records_read, records_loaded FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-002"],
        ).fetchone()

        assert result[0] == 0
        assert result[1] == 0


class TestCompleteIngestionRun:
    """Tests for completing ingestion runs successfully."""

    def test_complete_ingestion_run_changes_status_to_success(
        self, in_memory_connection
    ):
        """Completing a run changes status to SUCCESS."""
        create_ingestion_runs_table(in_memory_connection)

        started_at = datetime(2026, 9, 1, 10, 0, 0)
        completed_at = datetime(2026, 9, 1, 10, 5, 0)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-003",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=started_at,
        )

        complete_ingestion_run(
            in_memory_connection,
            run_id="test-run-003",
            completed_at=completed_at,
            records_read=150,
            records_loaded=150,
        )

        result = in_memory_connection.execute(
            "SELECT status FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-003"],
        ).fetchone()

        assert result[0] == "SUCCESS"

    def test_completed_at_is_populated(self, in_memory_connection):
        """Completion timestamp is stored correctly."""
        create_ingestion_runs_table(in_memory_connection)

        started_at = datetime(2026, 9, 1, 10, 0, 0)
        completed_at = datetime(2026, 9, 1, 10, 5, 0)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-004",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=started_at,
        )

        complete_ingestion_run(
            in_memory_connection,
            run_id="test-run-004",
            completed_at=completed_at,
            records_read=100,
            records_loaded=100,
        )

        result = in_memory_connection.execute(
            "SELECT completed_at FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-004"],
        ).fetchone()

        assert result[0] == completed_at

    def test_records_read_is_stored(self, in_memory_connection):
        """records_read counter is stored correctly."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-005",
            dataset_id="revolut",
            dataset_type="raw_transactions",
            source="Revolut",
            file_path="/data/raw/2026-09/revolut.csv",
            started_at=datetime.now(),
        )

        complete_ingestion_run(
            in_memory_connection,
            run_id="test-run-005",
            completed_at=datetime.now(),
            records_read=250,
            records_loaded=248,
        )

        result = in_memory_connection.execute(
            "SELECT records_read FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-005"],
        ).fetchone()

        assert result[0] == 250

    def test_records_loaded_is_stored(self, in_memory_connection):
        """records_loaded counter is stored correctly."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-006",
            dataset_id="revolut",
            dataset_type="raw_transactions",
            source="Revolut",
            file_path="/data/raw/2026-09/revolut.csv",
            started_at=datetime.now(),
        )

        complete_ingestion_run(
            in_memory_connection,
            run_id="test-run-006",
            completed_at=datetime.now(),
            records_read=250,
            records_loaded=248,
        )

        result = in_memory_connection.execute(
            "SELECT records_loaded FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-006"],
        ).fetchone()

        assert result[0] == 248


class TestFailIngestionRun:
    """Tests for failing ingestion runs."""

    def test_fail_ingestion_run_changes_status_to_failed(self, in_memory_connection):
        """Failing a run changes status to FAILED."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-007",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=datetime.now(),
        )

        fail_ingestion_run(
            in_memory_connection,
            run_id="test-run-007",
            completed_at=datetime.now(),
            error_message="File validation failed",
            records_read=50,
            records_loaded=0,
        )

        result = in_memory_connection.execute(
            "SELECT status FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-007"],
        ).fetchone()

        assert result[0] == "FAILED"

    def test_error_message_is_stored(self, in_memory_connection):
        """Error message is stored correctly."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-008",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=datetime.now(),
        )

        error_msg = "Missing required column: F.Valor"
        fail_ingestion_run(
            in_memory_connection,
            run_id="test-run-008",
            completed_at=datetime.now(),
            error_message=error_msg,
        )

        result = in_memory_connection.execute(
            "SELECT error_message FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-008"],
        ).fetchone()

        assert result[0] == error_msg

    def test_failure_counters_are_stored(self, in_memory_connection):
        """Failure counters are stored correctly."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-009",
            dataset_id="revolut",
            dataset_type="raw_transactions",
            source="Revolut",
            file_path="/data/raw/2026-09/revolut.csv",
            started_at=datetime.now(),
        )

        fail_ingestion_run(
            in_memory_connection,
            run_id="test-run-009",
            completed_at=datetime.now(),
            error_message="Database connection lost",
            records_read=75,
            records_loaded=50,
        )

        result = in_memory_connection.execute(
            "SELECT records_read, records_loaded FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-009"],
        ).fetchone()

        assert result[0] == 75
        assert result[1] == 50

    def test_failure_with_default_counters(self, in_memory_connection):
        """Failing early uses default counter values."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-010",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=datetime.now(),
        )

        # Fail without providing counters (use defaults)
        fail_ingestion_run(
            in_memory_connection,
            run_id="test-run-010",
            completed_at=datetime.now(),
            error_message="File not found",
        )

        result = in_memory_connection.execute(
            "SELECT records_read, records_loaded FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-010"],
        ).fetchone()

        assert result[0] == 0
        assert result[1] == 0


class TestNullableFields:
    """Tests for nullable field behavior."""

    def test_completed_at_is_null_for_running_status(self, in_memory_connection):
        """completed_at is NULL for RUNNING records."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-011",
            dataset_id="cash",
            dataset_type="raw_transactions",
            source="Cash",
            file_path="/data/input/cash.csv",
            started_at=datetime.now(),
        )

        result = in_memory_connection.execute(
            "SELECT completed_at FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-011"],
        ).fetchone()

        assert result[0] is None

    def test_error_message_is_null_for_success(self, in_memory_connection):
        """error_message is NULL for successful runs."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-012",
            dataset_id="bbva",
            dataset_type="raw_transactions",
            source="BBVA",
            file_path="/data/raw/2026-09/bbva.xlsx",
            started_at=datetime.now(),
        )

        complete_ingestion_run(
            in_memory_connection,
            run_id="test-run-012",
            completed_at=datetime.now(),
            records_read=100,
            records_loaded=100,
        )

        result = in_memory_connection.execute(
            "SELECT error_message FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-012"],
        ).fetchone()

        assert result[0] is None

    def test_error_message_is_null_for_running_status(self, in_memory_connection):
        """error_message is NULL for RUNNING records."""
        create_ingestion_runs_table(in_memory_connection)

        start_ingestion_run(
            in_memory_connection,
            run_id="test-run-013",
            dataset_id="revolut",
            dataset_type="raw_transactions",
            source="Revolut",
            file_path="/data/raw/2026-09/revolut.csv",
            started_at=datetime.now(),
        )

        result = in_memory_connection.execute(
            "SELECT error_message FROM metadata.ingestion_runs WHERE run_id = ?",
            ["test-run-013"],
        ).fetchone()

        assert result[0] is None
