"""Canonical entity support derived from YAML contracts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from fam_finance.contracts import ContractLoader, DataContract


def load_canonical_contract() -> DataContract:
    """Load the canonical transaction contract (source of truth for the schema)."""
    return ContractLoader().load_contract("canonical_transaction")


def canonical_field_names(contract: DataContract | None = None) -> list[str]:
    """Return canonical field names in contract order (required, then optional)."""
    if contract is None:
        contract = load_canonical_contract()
    names: list[str] = []
    for column in contract.all_columns:
        name = column.get("name")
        if name is None:
            raise ValueError(
                f"Canonical contract column is missing 'name': {column}. "
                "Use canonical contract as the schema source."
            )
        names.append(name)
    return names


def transaction_id_fields_by_source(contract: DataContract | None = None) -> dict[str, list[str]]:
    """Return identity fields per source from the canonical contract."""
    if contract is None:
        contract = load_canonical_contract()
    config = contract._data.get("transaction_id", {})
    source_fields = config.get("source_fields")
    if not isinstance(source_fields, dict):
        raise ValueError("Canonical contract is missing transaction_id.source_fields")
    return source_fields


def transaction_id_algorithm(contract: DataContract | None = None) -> tuple[str, str]:
    """Return (algorithm, encoding) for identity from the canonical contract."""
    if contract is None:
        contract = load_canonical_contract()
    config = contract._data.get("transaction_id", {})
    algorithm = config.get("algorithm", "sha256")
    encoding = config.get("encoding", "hex")
    return algorithm, encoding


@dataclass(frozen=True)
class IngestionMetadata:
    """Metadata supplied by the caller; not derived from entity data."""

    account: str
    source_file: str
    source_period: str
    ingestion_timestamp: datetime
    currency: str | None = None
