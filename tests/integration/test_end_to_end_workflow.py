"""Integration test for end-to-end workflow: discovery -> contract -> read -> validate."""

import pandas as pd
import pytest

from fam_finance.contracts import ContractLoader
from fam_finance.discovery import FileDiscovery
from fam_finance.readers import CsvReader, ExcelReader
from fam_finance.validation import InputValidator


@pytest.fixture
def test_workspace(tmp_path):
    """Create a temporary test workspace with files."""
    # Create directory structure
    raw_dir = tmp_path / "data" / "dev" / "raw" / "2026-08"
    input_dir = tmp_path / "data" / "dev" / "input"
    contracts_dir = tmp_path / "data" / "data_contracts"

    raw_dir.mkdir(parents=True)
    input_dir.mkdir(parents=True)
    contracts_dir.mkdir(parents=True)

    # Create a test CSV file in raw
    csv_file = raw_dir / "TestBank-test-202608-1.csv"
    csv_file.write_text(
        "date,description,amount\n2026-08-01,Test,100.50\n2026-08-02,Test2,200.00\n"
    )

    # Create a test managed input CSV
    budget_file = input_dir / "budget.csv"
    budget_file.write_text(
        "period,category,description,budget_amount,notes\n"
        "2026-08,Groceries,Supermarket,350.00,\n"
        "2026-08,Groceries,Bakery,150.00,\n"
    )

    # Create a simple contract for the CSV
    csv_contract = contracts_dir / "test_transactions.yml"
    csv_contract.write_text("""
dataset_id: test_transactions
dataset_type: raw_transaction
source: TestBank
file_format: csv
file_extension: .csv

csv_config:
  delimiter: ","
  encoding: "utf-8"
  header_row: 0
  skip_rows: 0

columns:
  required:
    - source_name: "date"
      canonical_name: "transaction_date"
      data_type: "date"
    - source_name: "description"
      canonical_name: "description"
      data_type: "string"
    - source_name: "amount"
      canonical_name: "amount"
      data_type: "decimal"

validation:
  allow_empty_file: false
  min_rows: 1
""")

    return tmp_path


def test_end_to_end_raw_file_workflow(test_workspace):
    """Test complete workflow: discover, load contract, read, validate."""
    # Step 1: Discover files
    discovery = FileDiscovery(test_workspace)
    raw_files = discovery.discover_raw_files()

    assert len(raw_files) == 1
    discovered_file = raw_files[0]
    assert discovered_file.file_name == "TestBank-test-202608-1"
    assert discovered_file.period == "2026-08"

    # Step 2: Load contract
    contracts_dir = test_workspace / "data" / "data_contracts"
    loader = ContractLoader(contracts_dir)
    contract = loader.load_contract("test_transactions")

    assert contract.dataset_id == "test_transactions"
    assert contract.file_format == "csv"

    # Step 3: Read file
    reader = CsvReader()
    df = reader.read(discovered_file.file_path, contract)

    assert len(df) == 2
    assert "date" in df.columns
    assert "description" in df.columns
    assert "amount" in df.columns

    # Step 4: Validate
    validator = InputValidator()
    validator.validate_all(discovered_file.file_path, contract, df)

    # If we got here, validation passed
    assert True


def test_end_to_end_managed_input_workflow(test_workspace):
    """Test complete workflow for managed input files."""
    # Step 1: Discover managed input
    discovery = FileDiscovery(test_workspace)
    budget_file = discovery.discover_managed_input("budget")

    assert budget_file is not None
    assert budget_file.file_name == "budget"
    assert budget_file.file_type == "managed_input"

    # Step 2: Load contract (using real budget contract)
    loader = ContractLoader()
    contract = loader.load_contract("budget")

    assert contract.dataset_id == "budget"

    # Step 3: Read file
    reader = CsvReader()
    df = reader.read(budget_file.file_path, contract)

    assert len(df) == 2
    assert "period" in df.columns
    assert "category" in df.columns
    assert "description" in df.columns
    assert "budget_amount" in df.columns

    # Step 4: Validate
    validator = InputValidator()
    validator.validate_all(budget_file.file_path, contract, df)

    # If we got here, validation passed
    assert True


def test_workflow_with_excel_file(tmp_path):
    """Test workflow with Excel file."""
    # Create test workspace
    raw_dir = tmp_path / "data" / "dev" / "raw" / "2026-08"
    raw_dir.mkdir(parents=True)

    # Create Excel file
    excel_file = raw_dir / "TestBank-test-202608-1.xlsx"
    data = {"id": [1, 2], "amount": [100.0, 200.0], "description": ["Test1", "Test2"]}
    pd.DataFrame(data).to_excel(excel_file, index=False, engine="openpyxl")

    # Create contract
    contracts_dir = tmp_path / "data" / "data_contracts"
    contracts_dir.mkdir(parents=True)

    excel_contract = contracts_dir / "test_excel.yml"
    excel_contract.write_text("""
dataset_id: test_excel
dataset_type: test
file_format: excel
file_extension: .xlsx

excel_config:
  worksheet: "Sheet1"
  header_row: 0
  skip_rows: 0

columns:
  required:
    - source_name: "id"
      canonical_name: "identifier"
      data_type: "integer"
    - source_name: "amount"
      canonical_name: "amount"
      data_type: "decimal"
    - source_name: "description"
      canonical_name: "description"
      data_type: "string"

validation:
  allow_empty_file: false
  min_rows: 1
""")

    # Discover
    discovery = FileDiscovery(tmp_path)
    files = discovery.discover_raw_files()
    assert len(files) == 1

    # Load contract
    loader = ContractLoader(contracts_dir)
    contract = loader.load_contract("test_excel")

    # Read
    reader = ExcelReader()
    df = reader.read(files[0].file_path, contract)

    assert len(df) == 2
    assert "id" in df.columns

    # Validate
    validator = InputValidator()
    validator.validate_all(files[0].file_path, contract, df)

    assert True


def test_workflow_validation_failure(test_workspace):
    """Test that validation properly catches errors."""
    # Create a file that violates the contract
    raw_dir = test_workspace / "data" / "dev" / "raw" / "2026-08"
    raw_dir.mkdir(exist_ok=True)  # Make sure it exists
    invalid_file = raw_dir / "invalid.csv"
    # Missing required "amount" column
    invalid_file.write_text("date,description\n2026-08-01,Test\n")

    # Create contract
    contracts_dir = test_workspace / "data" / "data_contracts"
    contract_file = contracts_dir / "invalid.yml"
    contract_file.write_text("""
dataset_id: invalid
dataset_type: test
file_format: csv
file_extension: .csv

csv_config:
  delimiter: ","
  encoding: "utf-8"
  header_row: 0

columns:
  required:
    - source_name: "date"
      canonical_name: "date"
      data_type: "date"
    - source_name: "description"
      canonical_name: "description"
      data_type: "string"
    - source_name: "amount"
      canonical_name: "amount"
      data_type: "decimal"

validation:
  allow_empty_file: false
  min_rows: 1
""")

    # Load and read
    loader = ContractLoader(contracts_dir)
    contract = loader.load_contract("invalid")

    reader = CsvReader()
    df = reader.read(invalid_file, contract)

    # Validation should fail
    validator = InputValidator()
    with pytest.raises(Exception) as exc_info:
        validator.validate_all(invalid_file, contract, df)

    assert "missing required columns" in str(exc_info.value)
