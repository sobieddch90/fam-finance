"""Unit tests for database schema utilities."""

from pathlib import Path

import pytest

from fam_finance.contracts import DataContract
from fam_finance.database_schema import (
    build_create_table_sql,
    get_destination_table,
    get_duckdb_type,
)


def make_contract(
    *,
    dataset_id: str = "test_dataset",
    dataset_type: str = "input",
    columns: dict | None = None,
) -> DataContract:
    """Create a DataContract for testing."""
    contract_data = {
        "dataset_id": dataset_id,
        "dataset_type": dataset_type,
        "file_format": "csv",
        "file_extension": ".csv",
        "columns": columns or {"required": [], "optional": []},
    }

    return DataContract(contract_data, Path("test.yml"))


class TestGetDuckDBType:
    """Tests for contract-to-DuckDB type mapping."""

    @pytest.mark.parametrize(
        ("data_type", "expected"),
        [
            ("string", "VARCHAR"),
            ("integer", "BIGINT"),
            ("date", "DATE"),
            ("timestamp", "TIMESTAMP"),
            ("boolean", "BOOLEAN"),
        ],
    )
    def test_maps_basic_types(
        self,
        data_type: str,
        expected: str,
    ) -> None:
        """Map supported basic contract types to DuckDB types."""
        column = {"data_type": data_type}

        assert get_duckdb_type(column) == expected

    def test_maps_decimal_using_precision_and_scale(self) -> None:
        """Map decimal using the precision and scale from the contract."""
        column = {
            "data_type": "decimal",
            "precision": 15,
            "scale": 2,
        }

        assert get_duckdb_type(column) == "DECIMAL(15, 2)"

    def test_rejects_unsupported_type(self) -> None:
        """Reject contract data types without a DuckDB mapping."""
        column = {"data_type": "unsupported"}

        with pytest.raises(
            ValueError,
            match="Unsupported contract data type",
        ):
            get_duckdb_type(column)

    @pytest.mark.parametrize(
        "column",
        [
            {"data_type": "decimal"},
            {"data_type": "decimal", "precision": 15},
            {"data_type": "decimal", "scale": 2},
        ],
    )
    def test_rejects_decimal_without_precision_or_scale(
        self,
        column: dict,
    ) -> None:
        """Reject decimal definitions missing precision or scale."""
        with pytest.raises(
            ValueError,
            match="precision and scale",
        ):
            get_duckdb_type(column)


class TestGetDestinationTable:
    """Tests for dataset-to-table destination mapping."""

    def test_transaction_dataset_maps_to_transactions_table(self) -> None:
        """All transaction datasets use the shared transactions table."""
        contract = make_contract(
            dataset_id="bbva",
            dataset_type="transaction",
        )

        assert get_destination_table(contract) == "raw.transactions"

    @pytest.mark.parametrize(
        "dataset_id",
        [
            "budget",
            "income",
            "category_rules",
            "family_members",
        ],
    )
    def test_input_dataset_maps_to_dataset_table(
        self,
        dataset_id: str,
    ) -> None:
        """Input datasets use their dataset ID as the destination table."""
        contract = make_contract(
            dataset_id=dataset_id,
            dataset_type="input",
        )

        assert get_destination_table(contract) == f"raw.{dataset_id}"

    def test_rejects_unsupported_dataset_type(self) -> None:
        """Reject dataset types that are not ingestion destinations."""
        contract = make_contract(
            dataset_type="canonical_transaction",
        )

        with pytest.raises(
            ValueError,
            match="not a valid ingestion destination",
        ):
            get_destination_table(contract)


class TestBuildCreateTableSQL:
    """Tests for CREATE TABLE SQL generation."""

    def test_builds_sql_for_input_contract(self) -> None:
        """Build CREATE TABLE SQL using canonical column names."""
        contract = make_contract(
            dataset_id="budget",
            dataset_type="input",
            columns={
                "required": [
                    {
                        "name": "category",
                        "data_type": "string",
                        "nullable": False,
                    },
                    {
                        "name": "amount",
                        "data_type": "decimal",
                        "precision": 15,
                        "scale": 2,
                        "nullable": False,
                    },
                ],
                "optional": [
                    {
                        "name": "notes",
                        "data_type": "string",
                        "nullable": True,
                    },
                ],
            },
        )

        sql = build_create_table_sql(contract)

        expected = """CREATE TABLE raw.budget (
    category VARCHAR NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    notes VARCHAR
);"""

        assert sql == expected

    def test_uses_canonical_name_for_source_contract(self) -> None:
        """Use canonical_name instead of source_name in the destination schema."""
        contract = make_contract(
            dataset_id="bbva",
            dataset_type="transaction",
            columns={
                "required": [
                    {
                        "source_name": "F.Valor",
                        "canonical_name": "created_date",
                        "data_type": "timestamp",
                        "nullable": False,
                    },
                ],
                "optional": [],
            },
        )

        sql = build_create_table_sql(contract)

        assert "created_date TIMESTAMP NOT NULL" in sql
        assert "F.Valor" not in sql

    def test_builds_sql_for_canonical_contract_with_explicit_table(
        self,
    ) -> None:
        """Build SQL for a canonical contract when destination is explicit."""
        contract = make_contract(
            dataset_id="canonical_transactions",
            dataset_type="canonical_transaction",
            columns={
                "required": [
                    {
                        "name": "transaction_id",
                        "data_type": "string",
                        "nullable": False,
                    },
                    {
                        "name": "amount",
                        "data_type": "decimal",
                        "precision": 15,
                        "scale": 2,
                        "nullable": False,
                    },
                ],
                "optional": [],
            },
        )

        sql = build_create_table_sql(
            contract,
            table_name="raw.transactions",
        )

        assert "CREATE TABLE raw.transactions (" in sql
        assert "transaction_id VARCHAR NOT NULL" in sql
        assert "amount DECIMAL(15, 2) NOT NULL" in sql

    def test_requires_explicit_table_for_canonical_contract(self) -> None:
        """Canonical contracts require an explicit destination table."""
        contract = make_contract(
            dataset_id="canonical_transactions",
            dataset_type="canonical_transaction",
        )

        with pytest.raises(
            ValueError,
            match="destination table must be provided",
        ):
            build_create_table_sql(contract)