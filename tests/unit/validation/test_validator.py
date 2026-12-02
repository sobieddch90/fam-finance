"""Unit tests for input validator."""

from pathlib import Path

import pandas as pd
import pytest

from fam_finance.contracts import ContractLoader
from fam_finance.validation import InputValidator, ValidationError


@pytest.fixture
def validator():
    """Provide an InputValidator instance."""
    return InputValidator()


@pytest.fixture
def test_contract():
    """Provide a test contract."""
    fixtures_dir = Path(__file__).parent.parent.parent / "fixtures" / "contracts"
    loader = ContractLoader(fixtures_dir)
    return loader.load_contract("test_contract")


def test_validate_file_structure_valid_data(validator, test_contract):
    """validate_file_structure accepts valid data."""
    df = pd.DataFrame({"id": [1, 2, 3], "amount": [100, 200, 300], "notes": ["a", "b", "c"]})

    # Should not raise
    validator.validate_file_structure(Path("test.csv"), test_contract, df)


def test_validate_file_structure_missing_required_column(validator, test_contract):
    """validate_file_structure raises error for missing required columns."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            # Missing "amount" column
            "notes": ["a", "b", "c"],
        }
    )

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_file_structure(Path("test.csv"), test_contract, df)

    assert "missing required columns" in str(exc_info.value)
    assert "amount" in str(exc_info.value)


def test_validate_file_structure_minimum_rows(validator, test_contract):
    """validate_file_structure validates minimum row count."""
    df = pd.DataFrame({"id": [], "amount": [], "notes": []})

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_file_structure(Path("test.csv"), test_contract, df)

    assert "requires at least 1 rows" in str(exc_info.value)


def test_validate_file_structure_all_null_required_column(validator, test_contract):
    """validate_file_structure raises error when required column is all null."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "amount": [None, None, None],  # All null
            "notes": ["a", "b", "c"],
        }
    )

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_file_structure(Path("test.csv"), test_contract, df)

    assert "contains only null values" in str(exc_info.value)


def test_validate_file_extension_valid(validator, test_contract):
    """validate_file_extension accepts matching extension."""
    # Should not raise
    validator.validate_file_extension(Path("test.csv"), test_contract)


def test_validate_file_extension_invalid(validator, test_contract):
    """validate_file_extension raises error for wrong extension."""
    with pytest.raises(ValidationError) as exc_info:
        validator.validate_file_extension(Path("test.xlsx"), test_contract)

    assert "extension '.xlsx'" in str(exc_info.value)
    assert "expects '.csv'" in str(exc_info.value)


def test_validate_unique_fields_no_duplicates(validator, test_contract):
    """validate_unique_fields accepts data with no duplicates."""
    df = pd.DataFrame({"id": [1, 2, 3], "amount": [100, 200, 300]})

    # Add unique constraint to contract
    test_contract._data["validation"]["unique_fields"] = ["id"]

    # Should not raise
    validator.validate_unique_fields(Path("test.csv"), test_contract, df)


def test_validate_unique_fields_with_duplicates(validator, test_contract):
    """validate_unique_fields raises error for duplicate values."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 1],  # Duplicate "1"
            "amount": [100, 200, 300],
        }
    )

    # Add unique constraint to contract
    test_contract._data["validation"]["unique_fields"] = ["id"]

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_unique_fields(Path("test.csv"), test_contract, df)

    assert "duplicate values" in str(exc_info.value)
    assert "unique field 'id'" in str(exc_info.value)

def test_validate_unique_together_no_duplicates(validator, test_contract):
    """validate_unique_fields accepts unique composite values."""
    df = pd.DataFrame(
        {
            "period": ["2026-09", "2026-09", "2026-10"],
            "category": ["Rent", "Groceries", "Rent"],
            "amount": [970, 600, 970],
        }
    )

    test_contract._data["validation"]["unique_together"] = [["period", "category"]]

    # Should not raise
    validator.validate_unique_fields(Path("test.csv"), test_contract, df)


def test_validate_unique_together_with_duplicates(validator, test_contract):
    """validate_unique_fields raises error for duplicate composite values."""
    df = pd.DataFrame(
        {
            "period": ["2026-09", "2026-09", "2026-09"],
            "category": ["Rent", "Groceries", "Rent"],
            "amount": [970, 600, 950],
        }
    )

    test_contract._data["validation"]["unique_together"] = [["period", "category"]]

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_unique_fields(Path("test.csv"), test_contract, df)

    assert "duplicate combinations" in str(exc_info.value)
    assert "period" in str(exc_info.value)
    assert "category" in str(exc_info.value)


def test_validate_unique_together_allows_repeated_individual_fields(
    validator, test_contract
):
    """validate_unique_together allows repeated values in individual fields."""
    df = pd.DataFrame(
        {
            "period": ["2026-09", "2026-09", "2026-09"],
            "category": ["Rent", "Groceries", "Utilities"],
            "amount": [970, 600, 200],
        }
    )

    test_contract._data["validation"]["unique_together"] = [["period", "category"]]

    # Both period and multiple categories repeat/are unique independently,
    # but every period/category combination is unique.
    validator.validate_unique_fields(Path("test.csv"), test_contract, df)


def test_validate_accepted_values_valid(validator):
    """validate_accepted_values accepts valid values."""
    contract_data = {
        "dataset_id": "test",
        "dataset_type": "test",
        "file_format": "csv",
        "file_extension": ".csv",
        "validation": {"accepted_expense_types": ["Fixed", "Variable", "Savings"]},
    }

    from fam_finance.contracts.loader import DataContract

    contract = DataContract(contract_data, Path("test.yml"))

    df = pd.DataFrame({"expense_type": ["Fixed", "Variable", "Savings"]})

    # Should not raise
    validator.validate_accepted_values(Path("test.csv"), contract, df)


def test_validate_accepted_values_invalid(validator):
    """validate_accepted_values raises error for invalid values."""
    contract_data = {
        "dataset_id": "test",
        "dataset_type": "test",
        "file_format": "csv",
        "file_extension": ".csv",
        "validation": {"accepted_expense_types": ["Fixed", "Variable", "Savings"]},
    }

    from fam_finance.contracts.loader import DataContract

    contract = DataContract(contract_data, Path("test.yml"))

    df = pd.DataFrame({"expense_type": ["Fixed", "Invalid", "Savings"]})

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_accepted_values(Path("test.csv"), contract, df)

    assert "invalid values" in str(exc_info.value)
    assert "expense_type" in str(exc_info.value)


def test_validate_accepted_values_ignores_nan(validator):
    """validate_accepted_values ignores NaN values."""
    contract_data = {
        "dataset_id": "test",
        "dataset_type": "test",
        "file_format": "csv",
        "file_extension": ".csv",
        "validation": {"accepted_expense_types": ["Fixed", "Variable"]},
    }

    from fam_finance.contracts.loader import DataContract

    contract = DataContract(contract_data, Path("test.yml"))

    df = pd.DataFrame({"expense_type": ["Fixed", None, "Variable"]})

    # Should not raise (NaN is acceptable for optional fields)
    validator.validate_accepted_values(Path("test.csv"), contract, df)


def test_validate_all_runs_all_checks(validator, test_contract):
    """validate_all runs all validation checks."""
    df = pd.DataFrame({"id": [1, 2, 3], "amount": [100, 200, 300], "notes": ["a", "b", "c"]})

    # Should not raise
    validator.validate_all(Path("test.csv"), test_contract, df)


def test_validate_all_fails_on_any_error(validator, test_contract):
    """validate_all raises error if any check fails."""
    df = pd.DataFrame(
        {
            "id": [1, 2, 3],
            # Missing "amount" column
            "notes": ["a", "b", "c"],
        }
    )

    with pytest.raises(ValidationError):
        validator.validate_all(Path("test.csv"), test_contract, df)


def test_validate_budget_contract():
    """Validate that the budget contract can be loaded and used."""
    loader = ContractLoader()
    contract = loader.load_contract("budget")

    validator = InputValidator()

    # Valid budget data: line items with distinct descriptions
    df = pd.DataFrame(
        {
            "period": ["2026-08", "2026-08", "2026-09"],
            "category": ["Rent", "Utilities & Connectivity", "Groceries"],
            "description": ["Alquiler Casa", "Luz", "Comida"],
            "budget_amount": [1200.00, 40.00, 400.00],
            "notes": [None, None, None],
        }
    )

    # Should not raise
    validator.validate_all(Path("budget.csv"), contract, df)


def test_validate_budget_contract_rejects_duplicate_line_items():
    """Duplicate (period, category, description) combinations must fail."""
    loader = ContractLoader()
    contract = loader.load_contract("budget")

    validator = InputValidator()

    df = pd.DataFrame(
        {
            "period": ["2026-08", "2026-08"],
            "category": ["Utilities & Connectivity", "Utilities & Connectivity"],
            "description": ["Luz", "Luz"],
            "budget_amount": [40.00, 35.00],
            "notes": [None, None],
        }
    )

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_all(Path("budget.csv"), contract, df)

    assert "unique" in str(exc_info.value).lower()


def test_validate_budget_contract_requires_description():
    """Budget rows without the description column must fail."""
    loader = ContractLoader()
    contract = loader.load_contract("budget")

    validator = InputValidator()

    # Legacy grain without the description column
    df = pd.DataFrame(
        {
            "period": ["2026-08"],
            "category": ["Rent"],
            "budget_amount": [1200.00],
            "notes": [None],
        }
    )

    with pytest.raises(ValidationError) as exc_info:
        validator.validate_all(Path("budget.csv"), contract, df)

    assert "description" in str(exc_info.value)
