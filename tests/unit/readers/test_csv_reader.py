"""Unit tests for CSV reader."""

from pathlib import Path

import pandas as pd
import pytest

from fam_finance.contracts import ContractLoader
from fam_finance.readers import CsvReader


@pytest.fixture
def csv_reader():
    """Provide a CsvReader instance."""
    return CsvReader()


@pytest.fixture
def test_contract():
    """Provide a test contract."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)
    return loader.load_contract("test_contract")


@pytest.fixture
def test_csv_file():
    """Provide path to a test CSV file."""
    return Path(__file__).parent.parent.parent / "fixtures" / "csv" / "simple_test.csv"


def test_csv_reader_supports_csv_format(csv_reader):
    """CsvReader supports 'csv' format."""
    assert csv_reader.supports_format("csv")
    assert csv_reader.supports_format("CSV")


def test_csv_reader_does_not_support_other_formats(csv_reader):
    """CsvReader does not support non-CSV formats."""
    assert not csv_reader.supports_format("excel")
    assert not csv_reader.supports_format("xlsx")


def test_csv_reader_reads_valid_file(csv_reader, test_contract, test_csv_file):
    """CsvReader can read a valid CSV file."""
    df = csv_reader.read(test_csv_file, test_contract)

    assert isinstance(df, pd.DataFrame)
    assert len(df) == 3
    assert "id" in df.columns
    assert "amount" in df.columns
    assert "notes" in df.columns


def test_csv_reader_raises_error_for_missing_file(csv_reader, test_contract, tmp_path):
    """CsvReader raises FileNotFoundError for missing files."""
    nonexistent_file = tmp_path / "nonexistent.csv"

    with pytest.raises(FileNotFoundError):
        csv_reader.read(nonexistent_file, test_contract)


def test_csv_reader_raises_error_for_empty_file_when_not_allowed(
    csv_reader, test_contract, tmp_path
):
    """CsvReader raises ValueError for empty files when contract does not allow it."""
    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("id,amount,notes\n")  # Header only

    with pytest.raises(ValueError) as exc_info:
        csv_reader.read(empty_file, test_contract)

    assert "empty" in str(exc_info.value).lower()


def test_csv_reader_validates_format_matches_contract(csv_reader, test_csv_file, test_contract):
    """CsvReader validates that contract format matches CSV."""
    # Modify contract to have wrong format
    test_contract._data["file_format"] = "excel"

    with pytest.raises(ValueError) as exc_info:
        csv_reader.read(test_csv_file, test_contract)

    assert "does not match CSV reader" in str(exc_info.value)


def test_csv_reader_handles_different_delimiters(csv_reader, test_contract, tmp_path):
    """CsvReader handles different delimiters from contract configuration."""
    semicolon_file = tmp_path / "semicolon.csv"
    semicolon_file.write_text("id;amount;notes\n1;100.50;Test\n")

    # Modify contract for semicolon delimiter
    test_contract._data["csv_config"]["delimiter"] = ";"

    df = csv_reader.read(semicolon_file, test_contract)

    assert len(df) == 1
    assert "id" in df.columns


def test_csv_reader_handles_skip_rows(csv_reader, test_contract, tmp_path):
    """CsvReader handles skip_rows configuration."""
    file_with_header_rows = tmp_path / "with_skip.csv"
    file_with_header_rows.write_text("Title Line\nMetadata Line\nid,amount,notes\n1,100,Test\n")

    # Configure to skip first 2 rows
    test_contract._data["csv_config"]["skip_rows"] = 2

    df = csv_reader.read(file_with_header_rows, test_contract)

    assert len(df) == 1
    assert "id" in df.columns


def test_csv_reader_preserves_source_column_names(csv_reader, test_contract, test_csv_file):
    """CsvReader preserves original source column names (does not rename)."""
    df = csv_reader.read(test_csv_file, test_contract)

    # Should have source names, not canonical names
    assert "id" in df.columns
    assert "identifier" not in df.columns


def test_csv_reader_handles_malformed_csv(csv_reader, test_contract, tmp_path):
    """CsvReader raises clear error for malformed CSV files."""
    malformed_file = tmp_path / "malformed.csv"
    malformed_file.write_text("id,amount,notes\n1,100\n2,200,extra,fields\n")

    # This should raise an error during pandas parsing
    with pytest.raises(ValueError):
        csv_reader.read(malformed_file, test_contract)
