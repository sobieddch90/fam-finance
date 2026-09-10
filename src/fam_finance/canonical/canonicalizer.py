"""Transform validated source DataFrames into canonical structures."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any

import pandas as pd

from fam_finance.canonical.models import (
    IngestionMetadata,
    canonical_field_names,
    load_canonical_contract,
    transaction_id_algorithm,
    transaction_id_fields_by_source,
)
from fam_finance.contracts import DataContract
from fam_finance.conversion import convert_value, is_missing, to_timestamp


class Canonicalizer:
    """
    Generic contract-driven canonicalization engine.

    Maps validated source DataFrames to canonical structures based on
    canonical and source contracts. Works with any canonical entity type.
    """

    def __init__(self, canonical_contract: DataContract | None = None) -> None:
        """
        Args:
            canonical_contract: Canonical schema contract. Loaded from
                canonical_transaction.yml when omitted.
        """
        self._canonical_contract = canonical_contract or load_canonical_contract()
        self._canonical_fields = canonical_field_names(self._canonical_contract)
        self._field_metadata = self._get_field_metadata()
        self._required_fields = self._get_required_fields()
        self._id_fields_by_source = transaction_id_fields_by_source(self._canonical_contract)
        self._id_algorithm, self._id_encoding = transaction_id_algorithm(self._canonical_contract)

    def canonicalize(
        self,
        df: pd.DataFrame,
        source_contract: DataContract,
        metadata: IngestionMetadata,
    ) -> pd.DataFrame:
        """
        Convert a validated source DataFrame into the canonical structure.

        Args:
            df: Validated source records (original source column names).
            source_contract: Contract for the source.
            metadata: Ingestion context (account, file name, period, timestamp).

        Returns:
            DataFrame whose columns match the canonical contract exactly.
        """
        records = [
            self._canonicalize_row(row, source_contract, metadata)
            for row in df.to_dict(orient="records")
        ]
        if not records:
            return pd.DataFrame(columns=self._canonical_fields)
        return pd.DataFrame(records, columns=self._canonical_fields)

    def _canonicalize_row(
        self,
        row: dict[str, Any],
        source_contract: DataContract,
        metadata: IngestionMetadata,
    ) -> dict[str, Any]:
        """
        Map one source row to canonical record.

        Returns a dictionary (not a dataclass), enabling generic operation
        across different canonical entity types.
        """
        source = source_contract.source
        if not source:
            raise ValueError(f"Source contract {source_contract.dataset_id} is missing 'source'")

        # Map source columns to canonical fields
        mapped = self._map_source_row(row, source_contract)

        # Cash records use one source date for both canonical date fields.
        self._apply_source_date_defaults(mapped, source_contract)

        # Apply metadata fallback for specific fields
        mapped = self._apply_metadata_fallback(mapped, metadata)

        # Add system/ingestion metadata
        mapped = self._add_system_metadata(mapped, source, metadata)

        # Validate required fields
        self._validate_required_fields(mapped, source)

        # Generate identity
        entity_id = self._build_identity(source, mapped)

        # Build final canonical record
        canonical_record = self._build_canonical_record(entity_id, mapped)

        return canonical_record

    def _map_source_row(self, row: dict[str, Any], source_contract: DataContract) -> dict[str, Any]:
        """Map source columns using the contract; skip names absent from the canonical schema."""
        mapped: dict[str, Any] = {}
        columns_by_source = {col["source_name"]: col for col in source_contract.all_columns}

        for source_name, canonical_name in source_contract.get_column_mapping().items():
            if canonical_name not in self._field_metadata:
                continue
            if source_name not in row:
                continue

            column_def = columns_by_source[source_name]
            mapped[canonical_name] = convert_value(row[source_name], column_def)

        return mapped

    def _apply_source_date_defaults(
        self,
        mapped: dict[str, Any],
        source_contract: DataContract,
    ) -> None:
        """Apply source date semantics that cannot be expressed as one-to-one mappings."""
        if (
            source_contract.source == "Cash"
            and "transaction_date" in self._field_metadata
            and is_missing(mapped.get("transaction_date"))
        ):
            mapped["transaction_date"] = mapped.get("created_date")

    def _apply_metadata_fallback(
        self,
        mapped: dict[str, Any],
        metadata: IngestionMetadata,
    ) -> dict[str, Any]:
        """
        Apply metadata fallback for specific fields.

        Account and currency use source value if present, otherwise metadata.
        """
        # Account: source > metadata
        if is_missing(mapped.get("account")):
            mapped["account"] = metadata.account

        # Currency: source > metadata
        if "currency" in self._field_metadata:
            if is_missing(mapped.get("currency")):
                mapped["currency"] = metadata.currency

        return mapped

    def _add_system_metadata(
        self,
        mapped: dict[str, Any],
        source: str,
        metadata: IngestionMetadata,
    ) -> dict[str, Any]:
        """Add system/ingestion metadata fields if they exist in canonical contract."""
        # Add source if in canonical contract
        if "source" in self._field_metadata:
            mapped["source"] = source

        # Add source_file if in canonical contract (filename only, not full path)
        if "source_file" in self._field_metadata:
            mapped["source_file"] = Path(metadata.source_file).name

        # Add source_period if in canonical contract
        if "source_period" in self._field_metadata:
            mapped["source_period"] = metadata.source_period

        # Add ingestion_timestamp if in canonical contract
        if "ingestion_timestamp" in self._field_metadata:
            mapped["ingestion_timestamp"] = to_timestamp(metadata.ingestion_timestamp)

        return mapped

    def _validate_required_fields(
        self,
        mapped: dict[str, Any],
        source: str,
    ) -> None:
        """
        Validate required fields are present (contract-driven).

        Checks all fields where nullable: false in the canonical contract.
        """
        for field_name in self._required_fields:
            value = mapped.get(field_name)
            if is_missing(value):
                raise ValueError(
                    f"Required field '{field_name}' is missing or null for source {source}"
                )

            # Validate data type matches expected type
            expected_type = self._field_metadata[field_name].get("data_type")
            if expected_type == "timestamp" and not isinstance(value, datetime):
                raise ValueError(
                    f"Field '{field_name}' must be timestamp, got {type(value).__name__}"
                )
            elif expected_type == "decimal" and not isinstance(value, Decimal):
                raise ValueError(
                    f"Field '{field_name}' must be decimal, got {type(value).__name__}"
                )

    def _build_identity(self, source: str, values: dict[str, Any]) -> str:
        """
        Build deterministic identity hash from contract-defined fields.

        Uses SHA-256 by default. Identity fields and algorithm come from
        the canonical contract.
        """
        identity_fields = self._id_fields_by_source.get(source)
        if identity_fields is None:
            # Try case-insensitive match
            for key, fields in self._id_fields_by_source.items():
                if key.lower() == source.lower():
                    identity_fields = fields
                    break
        if not identity_fields:
            raise ValueError(f"No identity fields defined for source {source}")

        if self._id_algorithm != "sha256":
            raise ValueError(f"Unsupported algorithm: {self._id_algorithm}")

        # Serialize identity values
        payload = [_serialize_identity_value(values.get(field)) for field in identity_fields]
        canonical_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        digest = hashlib.sha256(canonical_json.encode("utf-8"))

        if self._id_encoding != "hex":
            raise ValueError(f"Unsupported encoding: {self._id_encoding}")

        return digest.hexdigest()

    def _build_canonical_record(
        self,
        entity_id: str,
        mapped: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Build final canonical record in contract field order.

        The first field is assumed to be the identity field.
        """
        id_field_name = self._canonical_fields[0]

        # Build record with all canonical fields in order
        record = {id_field_name: entity_id}
        for field_name in self._canonical_fields:
            if field_name != id_field_name:
                record[field_name] = mapped.get(field_name)

        return record

    def _get_field_metadata(self) -> dict[str, dict[str, Any]]:
        """Get metadata for each canonical field."""
        return {col["name"]: col for col in self._canonical_contract.all_columns}

    def _get_required_fields(self) -> set[str]:
        """
        Get fields that are required (nullable: false).
        
        Excludes the identity field (first field) which is generated, not mapped.
        """
        required = set()
        id_field_name = self._canonical_fields[0] if self._canonical_fields else None
        
        for col in self._canonical_contract.all_columns:
            field_name = col["name"]
            if col.get("nullable") is False and field_name != id_field_name:
                required.add(field_name)
        return required


def _serialize_identity_value(value: Any) -> str | None:
    """
    Serialize a value for identity hashing.

    Maintains consistent format for deterministic hashing.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(value, Decimal):
        # Use fixed 2-decimal precision for identity stability
        quantum = Decimal("0.01")
        return format(value.quantize(quantum, rounding=ROUND_HALF_EVEN), "f")
    return str(value)
