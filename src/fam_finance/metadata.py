"""Ingestion run metadata management."""

from datetime import datetime

import duckdb


def create_ingestion_runs_table(connection: duckdb.DuckDBPyConnection) -> None:
    """
    Create the metadata.ingestion_runs table.

    This table tracks the lifecycle of ingestion runs for raw transaction files.
    The operation is idempotent.

    Args:
        connection: Active DuckDB connection.
    """
    connection.execute("""
        CREATE TABLE IF NOT EXISTS metadata.ingestion_runs (
            run_id VARCHAR NOT NULL,
            dataset_id VARCHAR NOT NULL,
            dataset_type VARCHAR NOT NULL,
            source VARCHAR NOT NULL,
            file_path VARCHAR NOT NULL,
            started_at TIMESTAMP NOT NULL,
            completed_at TIMESTAMP,
            status VARCHAR NOT NULL,
            records_read BIGINT NOT NULL DEFAULT 0,
            records_loaded BIGINT NOT NULL DEFAULT 0,
            error_message VARCHAR,
            PRIMARY KEY (run_id)
        )
    """)


def start_ingestion_run(
    connection: duckdb.DuckDBPyConnection,
    run_id: str,
    dataset_id: str,
    dataset_type: str,
    source: str,
    file_path: str,
    started_at: datetime,
) -> None:
    """
    Start an ingestion run by creating a RUNNING metadata record.

    Args:
        connection: Active DuckDB connection.
        run_id: Unique identifier for this ingestion run.
        dataset_id: Dataset identifier (e.g., contract dataset_id).
        dataset_type: Type of dataset (e.g., "raw_transactions").
        source: Source system (e.g., "BBVA", "Revolut").
        file_path: Path to the source file being ingested.
        started_at: Timestamp when ingestion started.
    """
    connection.execute(
        """
        INSERT INTO metadata.ingestion_runs (
            run_id,
            dataset_id,
            dataset_type,
            source,
            file_path,
            started_at,
            completed_at,
            status,
            records_read,
            records_loaded,
            error_message
        ) VALUES (?, ?, ?, ?, ?, ?, NULL, 'RUNNING', 0, 0, NULL)
        """,
        [run_id, dataset_id, dataset_type, source, file_path, started_at],
    )


def complete_ingestion_run(
    connection: duckdb.DuckDBPyConnection,
    run_id: str,
    completed_at: datetime,
    records_read: int,
    records_loaded: int,
) -> None:
    """
    Mark an ingestion run as successfully completed.

    Args:
        connection: Active DuckDB connection.
        run_id: Unique identifier for the ingestion run.
        completed_at: Timestamp when ingestion completed.
        records_read: Number of records read from source.
        records_loaded: Number of records loaded to database.
    """
    connection.execute(
        """
        UPDATE metadata.ingestion_runs
        SET status = 'SUCCESS',
            completed_at = ?,
            records_read = ?,
            records_loaded = ?
        WHERE run_id = ?
        """,
        [completed_at, records_read, records_loaded, run_id],
    )


def fail_ingestion_run(
    connection: duckdb.DuckDBPyConnection,
    run_id: str,
    completed_at: datetime,
    error_message: str,
    records_read: int = 0,
    records_loaded: int = 0,
) -> None:
    """
    Mark an ingestion run as failed.

    Args:
        connection: Active DuckDB connection.
        run_id: Unique identifier for the ingestion run.
        completed_at: Timestamp when the failure occurred.
        error_message: Description of the error that caused failure.
        records_read: Number of records read before failure (default: 0).
        records_loaded: Number of records loaded before failure (default: 0).
    """
    connection.execute(
        """
        UPDATE metadata.ingestion_runs
        SET status = 'FAILED',
            completed_at = ?,
            error_message = ?,
            records_read = ?,
            records_loaded = ?
        WHERE run_id = ?
        """,
        [completed_at, error_message, records_read, records_loaded, run_id],
    )
