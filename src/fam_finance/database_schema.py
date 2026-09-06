"""Database schema utilities for Fam-Finance."""

from __future__ import annotations

from typing import Any

from fam_finance.contracts import DataContract

# Mapping from contract data types to DuckDB data types.
TYPE_MAPPING: dict[str, str] = {
    "string": "VARCHAR",
    "integer": "BIGINT",
    "decimal": "DECIMAL",
    "date": "DATE",
    "timestamp": "TIMESTAMP",
    "boolean": "BOOLEAN",
}


def get_duckdb_type(column: dict[str, Any]) -> str:
    """
    Convert a contract column definition to a DuckDB data type.

    Decimal columns use the precision and scale defined by the contract.

    Args:
        column: Column definition from a data contract.

    Returns:
        DuckDB data type.

    Raises:
        ValueError: If the contract uses an unsupported data type or a
            decimal column is missing precision or scale.
    """
    data_type = column.get("data_type")

    if data_type not in TYPE_MAPPING:
        raise ValueError(f"Unsupported contract data type: {data_type}")

    if data_type == "decimal":
        precision = column.get("precision")
        scale = column.get("scale")

        if precision is None or scale is None:
            raise ValueError(
                "Decimal columns must define both precision and scale."
            )

        return f"DECIMAL({precision}, {scale})"

    return TYPE_MAPPING[data_type]


def get_destination_table(contract: DataContract) -> str:
    """
    Resolve the DuckDB destination table for a data contract.

    Transaction datasets are consolidated into raw.transactions.
    Managed input datasets use their dataset_id as the table name.

    Args:
        contract: Data contract.

    Returns:
        Fully qualified DuckDB destination table name.

    Raises:
        ValueError: If the dataset type is not supported as an ingestion
            destination.
    """
    if contract.dataset_type == "transaction":
        return "raw.transactions"

    if contract.dataset_type == "input":
        return f"raw.{contract.dataset_id}"

    raise ValueError(
        f"Dataset type '{contract.dataset_type}' is not a valid "
        "ingestion destination."
    )


def build_create_table_sql(
    contract: DataContract,
    table_name: str | None = None,
    primary_key: str | None = None,
) -> str:
    """
    Build a CREATE TABLE statement from a data contract.

    For source contracts, canonical_name is used because data written to
    DuckDB follows the canonical schema.

    For canonical contracts, name is used directly.

    Args:
        contract: Data contract.
        table_name: Optional destination table name. If omitted, the
            destination is resolved from the contract.
        primary_key: Optional PRIMARY KEY column name.

    Returns:
        SQL CREATE TABLE statement.
    """
    if table_name is None:
        if contract.is_canonical():
            raise ValueError(
                "A destination table must be provided for canonical contracts."
            )

        table_name = get_destination_table(contract)

    if primary_key is not None:
        contract_column_names = {
            column.get("name", column.get("canonical_name"))
            for column in contract.all_columns
        }

        if primary_key not in contract_column_names:
            raise ValueError(
                f"Primary key column '{primary_key}' not found in contract."
            )

    column_definitions = []

    for column in contract.all_columns:
        column_name = column.get("name", column.get("canonical_name"))

        if column_name is None:
            raise ValueError(
                f"Column definition is missing a field name: {column}"
            )

        duckdb_type = get_duckdb_type(column)

        nullable = column.get("nullable", True)
        nullability = "" if nullable else " NOT NULL"

        primary_key_constraint = ""
        if primary_key and column_name == primary_key:
            primary_key_constraint = " PRIMARY KEY"

        column_definitions.append(
            f"{column_name} {duckdb_type}{nullability}{primary_key_constraint}"
        )

    columns_sql = ",\n    ".join(column_definitions)

    return (
        f"CREATE TABLE {table_name} (\n"
        f"    {columns_sql}\n"
        f");"
    )