"""Unit tests for contract loader."""

from pathlib import Path

import pytest

from fam_finance.contracts import ContractLoader, DataContract


def test_contract_loader_initialization_with_default_path():
    """ContractLoader can be initialized with default path."""
    loader = ContractLoader()

    assert loader.contracts_dir.name == "data_contracts"
    assert "data" in str(loader.contracts_dir)


def test_contract_loader_initialization_with_custom_path(tmp_path):
    """ContractLoader can be initialized with custom contracts directory."""
    contracts_dir = tmp_path / "custom_contracts"
    contracts_dir.mkdir()

    loader = ContractLoader(contracts_dir)

    assert loader.contracts_dir == contracts_dir


def test_contract_loader_raises_error_for_missing_directory(tmp_path):
    """ContractLoader raises error when contracts directory does not exist."""
    nonexistent_dir = tmp_path / "nonexistent"

    with pytest.raises(FileNotFoundError) as exc_info:
        ContractLoader(nonexistent_dir)

    assert "Contracts directory not found" in str(exc_info.value)


def test_load_contract_from_test_fixtures():
    """ContractLoader can load a test contract from fixtures."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    contract = loader.load_contract("test_contract")

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == "test_contract"
    assert contract.file_format == "csv"


def test_load_contract_raises_error_for_missing_file(tmp_path):
    """ContractLoader raises error when contract file does not exist."""
    loader = ContractLoader(tmp_path)

    with pytest.raises(FileNotFoundError) as exc_info:
        loader.load_contract("nonexistent")

    assert "Contract file not found" in str(exc_info.value)


def test_load_contract_raises_error_for_invalid_yaml(tmp_path):
    """ContractLoader raises error when contract file is invalid YAML."""
    invalid_contract = tmp_path / "invalid.yml"
    invalid_contract.write_text("{ invalid yaml content ][")

    loader = ContractLoader(tmp_path)

    with pytest.raises(ValueError) as exc_info:
        loader.load_contract("invalid")

    assert "Failed to parse contract file" in str(exc_info.value)


def test_load_contract_raises_error_for_missing_required_fields(tmp_path):
    """ContractLoader raises error when contract is missing required fields."""
    incomplete_contract = tmp_path / "incomplete.yml"
    incomplete_contract.write_text("dataset_id: test\n")

    loader = ContractLoader(tmp_path)

    with pytest.raises(ValueError) as exc_info:
        loader.load_contract("incomplete")

    assert "missing required fields" in str(exc_info.value)


def test_list_contracts():
    """ContractLoader can list all available contracts."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    contracts = loader.list_contracts()

    assert "test_contract" in contracts
    assert isinstance(contracts, list)


def test_list_contracts_empty_directory(tmp_path):
    """ContractLoader returns empty list for directory with no contracts."""
    loader = ContractLoader(tmp_path)

    contracts = loader.list_contracts()

    assert contracts == []


def test_load_all_contracts():
    """ContractLoader can load all available contracts."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)

    contracts = loader.load_all_contracts()

    assert "test_contract" in contracts
    assert isinstance(contracts["test_contract"], DataContract)


def test_data_contract_properties():
    """DataContract provides access to contract properties."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)
    contract = loader.load_contract("test_contract")

    assert contract.dataset_id == "test_contract"
    assert contract.dataset_type == "test_type"
    assert contract.file_format == "csv"
    assert contract.file_extension == ".csv"
    assert contract.csv_config is not None
    assert contract.excel_config is None


def test_data_contract_column_access():
    """DataContract provides access to column definitions."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)
    contract = loader.load_contract("test_contract")

    required_cols = contract.get_required_source_columns()
    assert "id" in required_cols
    assert "amount" in required_cols

    all_cols = contract.get_all_source_columns()
    assert "id" in all_cols
    assert "amount" in all_cols
    assert "notes" in all_cols


def test_data_contract_column_mapping():
    """DataContract provides column mapping from source to canonical names."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)
    contract = loader.load_contract("test_contract")

    mapping = contract.get_column_mapping()

    assert mapping["id"] == "identifier"
    assert mapping["amount"] == "amount"
    assert mapping["notes"] == "notes"


def test_load_real_bbva_contract():
    """ContractLoader can load the real BBVA contract."""
    loader = ContractLoader()

    contract = loader.load_contract("bbva")

    assert contract.dataset_id == "bbva"
    assert contract.source == "BBVA"
    assert contract.file_format == "excel"
    assert contract.excel_config is not None


def test_load_real_revolut_contract():
    """ContractLoader can load the real Revolut contract."""
    loader = ContractLoader()

    contract = loader.load_contract("revolut")

    assert contract.dataset_id == "revolut"
    assert contract.source == "Revolut"
    assert contract.file_format == "csv"
    assert contract.csv_config is not None


def test_get_contract_by_source():
    """ContractLoader can find contracts by source name."""
    loader = ContractLoader()

    bbva_contract = loader.get_contract_by_source("BBVA")
    assert bbva_contract is not None
    assert bbva_contract.dataset_id == "bbva"

    revolut_contract = loader.get_contract_by_source("Revolut")
    assert revolut_contract is not None
    assert revolut_contract.dataset_id == "revolut"

    unknown_contract = loader.get_contract_by_source("Unknown")
    assert unknown_contract is None
