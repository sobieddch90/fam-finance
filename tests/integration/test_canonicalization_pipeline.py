"""Integration tests for Phase 2 canonicalization pipeline."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from fam_finance.ingestion import ingest_file


@pytest.fixture
def fixtures_dir() -> Path:
    """Return path to test fixtures directory."""
    return Path(__file__).parent.parent / "fixtures" / "raw" / "2026-07"


def test_bbva_complete_pipeline(fixtures_dir):
    """BBVA file processes through complete pipeline to canonical DataFrame."""
    file_path = fixtures_dir / "test_bbva.xlsx"
    
    result = ingest_file(file_path, account="test-account", currency="EUR")
    
    # Verify DataFrame is returned
    assert isinstance(result, pd.DataFrame)
    
    # Verify expected number of transactions
    assert len(result) == 2
    
    # Verify canonical columns exist
    expected_columns = [
        "transaction_id",
        "source",
        "account",
        "created_date",
        "transaction_date",
        "description",
        "amount",
        "currency",
        "source_file",
        "source_period",
        "ingestion_timestamp",
    ]
    for col in expected_columns:
        assert col in result.columns, f"Missing column: {col}"
    
    # Verify source metadata
    row = result.iloc[0]
    assert row["source"] == "BBVA"
    assert row["account"] == "test-account"
    assert row["source_period"] == "2026-07"
    assert row["currency"] == "EUR"
    
    # Verify transaction ID is generated
    assert isinstance(row["transaction_id"], str)
    assert len(row["transaction_id"]) == 64  # SHA-256 hex
    
    # Verify data types
    assert isinstance(row["created_date"], datetime)
    assert isinstance(row["amount"], Decimal)
    
    # Verify specific transaction data
    assert row["description"] == "Test Supermarket"
    assert row["amount"] == Decimal("-45.50")
    
    # Verify second transaction
    row2 = result.iloc[1]
    assert row2["description"] == "Test Restaurant"
    assert row2["amount"] == Decimal("-28.75")


def test_revolut_complete_pipeline(fixtures_dir):
    """Revolut file processes through complete pipeline to canonical DataFrame."""
    file_path = fixtures_dir / "test_revolut.csv"
    
    result = ingest_file(file_path, account="joint-account", currency="EUR")
    
    # Verify DataFrame is returned
    assert isinstance(result, pd.DataFrame)
    
    # Verify expected number of transactions
    assert len(result) == 2
    
    # Verify source metadata
    row = result.iloc[0]
    assert row["source"] == "Revolut"
    assert row["account"] == "joint-account"
    assert row["source_period"] == "2026-07"
    
    # Verify transaction ID is generated
    assert isinstance(row["transaction_id"], str)
    assert len(row["transaction_id"]) == 64
    
    # Verify Revolut-specific fields
    assert row["transaction_type"] == "CARD_PAYMENT"
    assert row["state"] == "COMPLETED"
    assert row["product"] == "Current"
    
    # Verify transaction data
    assert row["description"] == "Test Coffee Shop"
    assert row["amount"] == Decimal("-3.50")
    assert isinstance(row["created_date"], datetime)
    assert isinstance(row["transaction_date"], datetime)


def test_cash_complete_pipeline(fixtures_dir):
    """Cash file processes through complete pipeline to canonical DataFrame."""
    file_path = fixtures_dir / "test_cash.csv"
    
    result = ingest_file(file_path, account="cash-wallet", currency="EUR")
    
    # Verify DataFrame is returned
    assert isinstance(result, pd.DataFrame)
    
    # Verify expected number of transactions
    assert len(result) == 2
    
    # Verify source metadata
    row = result.iloc[0]
    assert row["source"] == "Cash"
    assert row["account"] == "cash-wallet"
    assert row["source_period"] == "2026-07"
    assert row["currency"] == "EUR"
    
    # Verify transaction ID is generated
    assert isinstance(row["transaction_id"], str)
    assert len(row["transaction_id"]) == 64
    
    # Verify Cash uses one source date for both canonical date fields
    assert isinstance(row["created_date"], datetime)
    assert row["transaction_date"] == row["created_date"]
    
    # Verify transaction data
    assert row["description"] == "Test Bakery"
    assert row["amount"] == Decimal("5.50")
    assert row["notes"] == "Morning pastries"
    assert row["location"] == "Downtown"


def test_unknown_source_fails(tmp_path):
    """File with unknown source identifier fails clearly."""
    # Create a file with unknown source name
    unknown_file = tmp_path / "2026-07" / "unknown_source_file.csv"
    unknown_file.parent.mkdir(parents=True)
    unknown_file.write_text("col1,col2\nval1,val2\n")
    
    with pytest.raises(ValueError, match="Could not resolve source contract"):
        ingest_file(unknown_file, account="test-account")


def test_ambiguous_source_fails(tmp_path, monkeypatch):
    """File matching multiple sources fails clearly."""
    # Create a file that could match multiple sources
    # This is a synthetic test - in practice, source names should be distinctive
    ambiguous_file = tmp_path / "2026-07" / "BBVA_Revolut_test.csv"
    ambiguous_file.parent.mkdir(parents=True)
    ambiguous_file.write_text("col1,col2\nval1,val2\n")
    
    with pytest.raises(ValueError, match="Ambiguous source resolution"):
        ingest_file(ambiguous_file, account="test-account")


def test_validation_failure(tmp_path):
    """Invalid file fails validation before canonicalization."""
    # Create a BBVA file missing required columns
    invalid_file = tmp_path / "2026-07" / "test_bbva_invalid.xlsx"
    invalid_file.parent.mkdir(parents=True)
    
    # Create Excel file with missing required columns
    import pandas as pd
    df = pd.DataFrame({"wrong_column": ["value1", "value2"]})
    with pd.ExcelWriter(invalid_file, engine='openpyxl') as writer:
        # Add empty rows to match BBVA header position
        empty_df = pd.DataFrame([[""] * 1] * 4)
        empty_df.to_excel(writer, sheet_name="Informe BBVA", index=False, header=False)
        df.to_excel(writer, sheet_name="Informe BBVA", index=False, startrow=4)
    
    # Should fail at validation step
    with pytest.raises(Exception):  # ValidationError or similar
        ingest_file(invalid_file, account="test-account")


def test_all_sources_produce_deterministic_ids(fixtures_dir):
    """Transaction IDs are deterministic across invocations."""
    bbva_file = fixtures_dir / "test_bbva.xlsx"
    
    # Process same file twice
    result1 = ingest_file(bbva_file, account="test-account", currency="EUR")
    result2 = ingest_file(bbva_file, account="test-account", currency="EUR")
    
    # Transaction IDs should be identical
    assert result1.iloc[0]["transaction_id"] == result2.iloc[0]["transaction_id"]
    assert result1.iloc[1]["transaction_id"] == result2.iloc[1]["transaction_id"]


def test_currency_parameter_used(fixtures_dir):
    """Currency parameter is passed to canonicalization."""
    file_path = fixtures_dir / "test_cash.csv"
    
    # Cash doesn't provide currency in source, so metadata currency is used
    result = ingest_file(file_path, account="cash-wallet", currency="USD")
    
    # Currency from parameter should be used
    assert result.iloc[0]["currency"] == "USD"


def test_account_parameter_required():
    """Account parameter is required (no default)."""
    # This test verifies the function signature requires account
    import inspect

    from fam_finance.ingestion.pipeline import ingest_file
    
    sig = inspect.signature(ingest_file)
    account_param = sig.parameters["account"]
    
    # Account should not have a default value
    assert account_param.default == inspect.Parameter.empty


def test_period_extraction_from_path(tmp_path):
    """Period is correctly extracted from parent directory."""
    # Create file in YYYY-MM directory
    period_dir = tmp_path / "2026-08"
    period_dir.mkdir(parents=True)
    test_file = period_dir / "test_revolut.csv"
    
    # Copy fixture content
    fixtures_dir = Path(__file__).parent.parent / "fixtures" / "raw" / "2026-07"
    import shutil
    shutil.copy(fixtures_dir / "test_revolut.csv", test_file)
    
    result = ingest_file(test_file, account="test-account", currency="EUR")
    
    # Period should be extracted from parent directory
    assert result.iloc[0]["source_period"] == "2026-08"


def test_period_unknown_for_non_standard_path(tmp_path):
    """Period is 'unknown' when parent directory is not YYYY-MM format."""
    # Create file in non-standard directory
    non_standard_dir = tmp_path / "raw_files"
    non_standard_dir.mkdir(parents=True)
    test_file = non_standard_dir / "test_revolut.csv"
    
    # Copy fixture content
    fixtures_dir = Path(__file__).parent.parent / "fixtures" / "raw" / "2026-07"
    import shutil
    shutil.copy(fixtures_dir / "test_revolut.csv", test_file)
    
    result = ingest_file(test_file, account="test-account", currency="EUR")
    
    # Period should be 'unknown'
    assert result.iloc[0]["source_period"] == "unknown"
