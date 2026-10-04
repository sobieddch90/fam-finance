"""Tests for transaction ingestion orchestration.

All account configuration used here is synthetic and written to a temporary
file via the ``accounts_config`` fixture.  No test depends on the developer's
local data/accounts.yml.  No real personal names appear in this file.
"""

from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

import duckdb
import pandas as pd
import pytest
import yaml

import fam_finance.ingestion.orchestrator as orchestrator_module
from fam_finance.accounts import AccountResolver
from fam_finance.database import get_connection as create_connection
from fam_finance.discovery import DiscoveredFile
from fam_finance.ingestion.orchestrator import IngestionOrchestrator

# ---------------------------------------------------------------------------
# Synthetic account configuration
# ---------------------------------------------------------------------------

#: Anonymous account configuration used in all orchestrator tests.
#: personA supports BBVA + Revolut; personB supports BBVA only.
_SYNTHETIC_ACCOUNTS = {
    "accounts": [
        {"id": "personA", "sources": ["BBVA", "Revolut"]},
        {"id": "personB", "sources": ["BBVA"]},
        {"id": "joint", "sources": ["BBVA", "Revolut"]},
        {"id": "cash", "sources": ["Cash"]},
    ]
}


@pytest.fixture
def accounts_config(tmp_path: Path) -> Path:
    """Write the synthetic account config to a temp file and return its path."""
    config_path = tmp_path / "accounts.yml"
    config_path.write_text(yaml.dump(_SYNTHETIC_ACCOUNTS), encoding="utf-8")
    return config_path


# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------


def _discovered_transaction(source: str, account: str, sequence: int = 1) -> DiscoveredFile:
    """Create transaction discovery metadata for an orchestration test."""
    return DiscoveredFile(
        file_path=Path(f"/tmp/{source}-{account}-202607-{sequence}.csv"),
        file_type="raw_transaction",
        period="2026-07",
        file_extension=".csv",
        file_name=f"{source}-{account}-202607-{sequence}",
        source=source,
        account=account,
        filename_period="202607",
        sequence=sequence,
    )


# ---------------------------------------------------------------------------
# Main orchestrator fixture
# ---------------------------------------------------------------------------


@pytest.fixture
def orchestrator(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    accounts_config: Path,
):
    """Create an orchestrator with mocked file processing and writer dependencies.

    The orchestrator uses an anonymous synthetic AccountResolver backed by a
    temporary accounts.yml, so no test depends on the developer's local
    data/accounts.yml.
    """
    instance = IngestionOrchestrator()
    instance.discovery = Mock()
    instance.writer = Mock()
    # Inject the isolated synthetic resolver — no dependency on the real file
    instance.account_resolver = AccountResolver(accounts_config)

    database_path = tmp_path / "orchestration.duckdb"
    monkeypatch.setattr(
        orchestrator_module,
        "get_connection",
        lambda: create_connection(database_path),
    )

    pipeline_calls: list[dict[str, object]] = []

    def fake_ingest_file_with_contract(
        file_path, contract, account, currency, source_period
    ):
        pipeline_calls.append(
            {
                "file_path": file_path,
                "contract": contract,
                "account": account,
                "currency": currency,
                "source_period": source_period,
            }
        )
        return pd.DataFrame({"transaction_id": ["test-transaction"]})

    monkeypatch.setattr(
        orchestrator_module,
        "ingest_file_with_contract",
        fake_ingest_file_with_contract,
    )
    instance.pipeline_calls = pipeline_calls
    instance.database_path = database_path
    return instance


# ---------------------------------------------------------------------------
# Transaction file processing
# ---------------------------------------------------------------------------


def test_orchestrator_processes_one_discovered_transaction_file(orchestrator):
    """A discovered transaction is passed to the pipeline using its filename account."""
    discovered = _discovered_transaction("BBVA", "personA")
    orchestrator.discovery.discover_raw_files.return_value = [discovered]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    assert orchestrator.pipeline_calls[0]["file_path"] == discovered.file_path
    assert orchestrator.pipeline_calls[0]["account"] == "personA"
    assert orchestrator.pipeline_calls[0]["source_period"] == "2026-07"
    orchestrator.writer.write.assert_called_once()


def test_orchestrator_processes_multiple_bbva_accounts(orchestrator):
    """All BBVA files in the selected input directory are processed."""
    orchestrator.discovery.discover_raw_files.return_value = [
        _discovered_transaction("BBVA", "personA"),
        _discovered_transaction("BBVA", "personB"),
        _discovered_transaction("BBVA", "joint"),
    ]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    assert [call["account"] for call in orchestrator.pipeline_calls] == [
        "personA",
        "personB",
        "joint",
    ]
    assert orchestrator.writer.write.call_count == 3


# ---------------------------------------------------------------------------
# Account resolver regression: case-insensitive resolution
# ---------------------------------------------------------------------------


def test_orchestrator_resolves_account_case_insensitively(orchestrator):
    """A discovered filename with 'Joint' resolves to the canonical 'joint'.

    Regression: the file system may name a file BBVA-Joint-202607-1.xlsx while
    accounts.yml configures the canonical identifier as 'joint'.  The
    orchestrator must resolve the filename account to the canonical form before
    passing it to the ingestion pipeline.
    """
    # Filename contains "Joint" (mixed case); canonical config has "joint"
    discovered = _discovered_transaction("BBVA", "Joint")
    orchestrator.discovery.discover_raw_files.return_value = [discovered]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    # Pipeline must receive the canonical lower-case identifier
    assert orchestrator.pipeline_calls[0]["account"] == "joint"


def test_orchestrator_resolves_uppercase_account_to_canonical(orchestrator):
    """A filename with 'JOINT' resolves to canonical 'joint'."""
    discovered = _discovered_transaction("BBVA", "JOINT")
    orchestrator.discovery.discover_raw_files.return_value = [discovered]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    assert orchestrator.pipeline_calls[0]["account"] == "joint"


# ---------------------------------------------------------------------------
# Source/account validation
# ---------------------------------------------------------------------------


def test_orchestrator_validates_discovered_source_account(
    orchestrator, accounts_config: Path
):
    """Every bank file is validated through AccountResolver before processing."""
    resolver = Mock(wraps=AccountResolver(accounts_config))
    orchestrator.account_resolver = resolver
    orchestrator.discovery.discover_raw_files.return_value = [
        _discovered_transaction("Revolut", "joint")
    ]

    orchestrator.ingest_transactions_source("Revolut", "2026-07")

    resolver.is_valid_source_account.assert_called_once_with("Revolut", "joint")


def test_invalid_source_account_combination_fails_before_pipeline(orchestrator):
    """Invalid filename source/account combinations fail clearly."""
    resolver = Mock()
    resolver.resolve_account.return_value = "personB"
    resolver.is_valid_source_account.return_value = False
    orchestrator.account_resolver = resolver
    orchestrator.discovery.discover_raw_files.return_value = [
        _discovered_transaction("Revolut", "personB")
    ]

    with pytest.raises(ValueError, match="Invalid source/account combination"):
        orchestrator.ingest_transactions_source("Revolut", "2026-07")

    assert orchestrator.pipeline_calls == []


def test_orchestrator_has_no_default_account(orchestrator):
    """Accounts are per-file metadata rather than orchestrator configuration."""
    assert not hasattr(orchestrator, "account")


# ---------------------------------------------------------------------------
# Metadata recording
# ---------------------------------------------------------------------------


def test_transaction_ingestion_records_metadata(orchestrator):
    """Each processed transaction file creates a successful ingestion-run record."""
    discovered = _discovered_transaction("BBVA", "joint")
    orchestrator.discovery.discover_raw_files.return_value = [discovered]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    connection = duckdb.connect(str(orchestrator.database_path))
    try:
        row = connection.execute(
            """
            SELECT dataset_id, source, file_path, status, records_read, records_loaded
            FROM metadata.ingestion_runs
            """
        ).fetchone()
    finally:
        connection.close()

    assert row == ("bbva", "BBVA", str(discovered.file_path), "SUCCESS", 1, 1)


def test_transaction_pipeline_failure_marks_metadata_run_failed(
    orchestrator, monkeypatch
):
    """A pipeline error marks its already-started ingestion run as failed."""
    discovered = _discovered_transaction("BBVA", "personA")
    orchestrator.discovery.discover_raw_files.return_value = [discovered]
    pipeline_error = RuntimeError("pipeline failed")
    monkeypatch.setattr(
        orchestrator_module,
        "ingest_file_with_contract",
        Mock(side_effect=pipeline_error),
    )

    with pytest.raises(Exception, match="Failed to ingest") as exc_info:
        orchestrator.ingest_transactions_source("BBVA", "2026-07")

    assert exc_info.value.__cause__ is pipeline_error
    connection = duckdb.connect(str(orchestrator.database_path))
    try:
        row = connection.execute(
            "SELECT status, error_message FROM metadata.ingestion_runs"
        ).fetchone()
    finally:
        connection.close()

    assert row == ("FAILED", "pipeline failed")


def test_transaction_sequences_create_independent_metadata_runs(orchestrator):
    """Separate sequence files for one account are processed as separate runs."""
    first = _discovered_transaction("BBVA", "personA", sequence=1)
    second = _discovered_transaction("BBVA", "personA", sequence=2)
    orchestrator.discovery.discover_raw_files.return_value = [first, second]

    orchestrator.ingest_transactions_source("BBVA", "2026-07")

    connection = duckdb.connect(str(orchestrator.database_path))
    try:
        runs = connection.execute(
            "SELECT file_path, status FROM metadata.ingestion_runs ORDER BY file_path"
        ).fetchall()
    finally:
        connection.close()

    assert orchestrator.writer.write.call_count == 2
    assert runs == [
        (str(first.file_path), "SUCCESS"),
        (str(second.file_path), "SUCCESS"),
    ]


# ---------------------------------------------------------------------------
# Cash ingestion
# ---------------------------------------------------------------------------


def test_cash_ingestion_remains_dedicated_to_annual_discovery(orchestrator):
    """Cash uses annual discovery and does not require source account validation."""
    orchestrator.account_resolver = Mock()
    discovered = DiscoveredFile(
        file_path=Path("/tmp/2026.csv"),
        file_type="raw_transaction",
        period="2026",
        file_extension=".csv",
        file_name="2026",
    )
    orchestrator.discovery.discover_cash.return_value = discovered

    orchestrator.ingest_cash(2026)

    orchestrator.discovery.discover_cash.assert_called_once_with(2026)
    assert orchestrator.pipeline_calls[0]["account"] == "cash"
    assert orchestrator.pipeline_calls[0]["source_period"] == "2026"
    orchestrator.account_resolver.is_valid_source_account.assert_not_called()


def test_cash_ingestion_uses_current_year_when_not_supplied(orchestrator):
    """The optional Cash year resolves to the current year without an undefined name."""
    orchestrator.discovery.discover_cash.return_value = None

    orchestrator.ingest_cash()

    orchestrator.discovery.discover_cash.assert_called_once_with(datetime.now().year)


def test_ingest_all_uses_the_transaction_period_year_for_cash(orchestrator):
    """A full run requests the annual Cash file for the selected period's year."""
    orchestrator.ingest_inputs = Mock()
    orchestrator.ingest_transactions = Mock()
    orchestrator.ingest_cash = Mock()

    orchestrator.ingest_all("2026-07")

    orchestrator.ingest_cash.assert_called_once_with(2026)
