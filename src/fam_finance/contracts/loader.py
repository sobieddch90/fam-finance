"""Data contract loading and management."""

from pathlib import Path
from typing import Any

import yaml

from fam_finance.path_utils import get_project_root


class DataContract:
    """
    Represents a data contract for an input dataset.

    Provides typed access to contract properties and validation rules.
    """

    def __init__(self, contract_data: dict[str, Any], contract_path: Path) -> None:
        """
        Initialize a DataContract from parsed YAML data.

        Args:
            contract_data: Dictionary containing the parsed contract data.
            contract_path: Path to the contract file (for error reporting).
        """
        self._data = contract_data
        self._path = contract_path

    @property
    def dataset_id(self) -> str:
        """Get the dataset identifier."""
        return self._data["dataset_id"]

    @property
    def dataset_type(self) -> str:
        """Get the dataset type."""
        return self._data["dataset_type"]

    @property
    def source(self) -> str | None:
        """Get the source name (for transaction sources)."""
        return self._data.get("source")

    @property
    def file_format(self) -> str:
        """Get the expected file format."""
        return self._data["file_format"]

    @property
    def file_extension(self) -> str:
        """Get the expected file extension."""
        return self._data["file_extension"]

    @property
    def csv_config(self) -> dict[str, Any] | None:
        """Get CSV-specific configuration."""
        return self._data.get("csv_config")

    @property
    def excel_config(self) -> dict[str, Any] | None:
        """Get Excel-specific configuration."""
        return self._data.get("excel_config")

    @property
    def columns(self) -> dict[str, list[dict[str, Any]]]:
        """Get column definitions."""
        return self._data.get("columns", {"required": [], "optional": []})

    @property
    def required_columns(self) -> list[dict[str, Any]]:
        """Get required column definitions."""
        return self.columns.get("required", [])

    @property
    def optional_columns(self) -> list[dict[str, Any]]:
        """Get optional column definitions."""
        return self.columns.get("optional", [])

    @property
    def all_columns(self) -> list[dict[str, Any]]:
        """Get all column definitions (required + optional)."""
        return self.required_columns + self.optional_columns

    @property
    def validation(self) -> dict[str, Any]:
        """Get validation rules."""
        return self._data.get("validation", {})

    @property
    def identity_fields(self) -> list[str] | None:
        """Get transaction identity fields (for deduplication)."""
        return self._data.get("identity_fields")

    @property
    def account_config(self) -> dict[str, Any] | None:
        """Get account configuration."""
        return self._data.get("account_config")

    @property
    def contract_path(self) -> Path:
        """Get the path to the contract file."""
        return self._path

    def is_canonical(self) -> bool:
        """
        Check if this is a canonical/logical contract.

        Canonical contracts define logical structures (e.g., canonical_transaction)
        and do not require file_format/file_extension.

        Returns:
            True if this is a canonical contract, False if file-based.
        """
        return str(self.dataset_type).startswith("canonical")

    def get_section(self, key: str, default: Any = None) -> Any:
        """Return a top-level contract section by key."""
        return self._data.get(key, default)

    @property
    def transaction_id_config(self) -> dict[str, Any] | None:
        """Return transaction_id configuration when present."""
        config = self._data.get("transaction_id")
        return config if isinstance(config, dict) else None

    def get_field_names(self) -> list[str]:
        """
        Return field names in contract order.

        Canonical contracts use `name`; source contracts use `canonical_name`.
        """
        names: list[str] = []
        for column in self.all_columns:
            name = column.get("name", column.get("canonical_name"))
            if name is None:
                raise ValueError(f"Column definition is missing a field name: {column}")
            names.append(name)
        return names

    def get_column_definitions_by_name(self) -> dict[str, dict[str, Any]]:
        """Map logical field names to their column definitions."""
        definitions: dict[str, dict[str, Any]] = {}
        for column in self.all_columns:
            name = column.get("name", column.get("canonical_name"))
            if name is not None:
                definitions[name] = column
        return definitions

    def get_required_source_columns(self) -> list[str]:
        """
        Get the list of required source column names.

        Returns:
            List of source column names that must be present in the input file.
        """
        return [col["source_name"] for col in self.required_columns]

    def get_all_source_columns(self) -> list[str]:
        """
        Get the list of all source column names (required + optional).

        Returns:
            List of all source column names defined in the contract.
        """
        return [col["source_name"] for col in self.all_columns]

    def get_column_mapping(self) -> dict[str, str]:
        """
        Get a mapping from source column names to canonical names.

        Returns:
            Dictionary mapping source names to canonical names.
        """
        return {col["source_name"]: col["canonical_name"] for col in self.all_columns}

    def __repr__(self) -> str:
        """Return string representation of the contract."""
        file_format = self._data.get("file_format")
        if file_format:
            return f"DataContract(dataset_id='{self.dataset_id}', file_format='{file_format}')"
        return f"DataContract(dataset_id='{self.dataset_id}', dataset_type='{self.dataset_type}')"


class ContractLoader:
    """
    Loads and manages data contracts from YAML files.
    """

    def __init__(self, contracts_dir: Path | None = None) -> None:
        """
        Initialize the contract loader.

        Args:
            contracts_dir: Optional path to the contracts directory.
                          If None, uses the default path: data/data_contracts/
        """
        if contracts_dir is None:
            project_root = get_project_root()
            contracts_dir = project_root / "data" / "data_contracts"

        self.contracts_dir = contracts_dir

        if not self.contracts_dir.exists():
            raise FileNotFoundError(
                f"Contracts directory not found: {self.contracts_dir}. "
                f"Please ensure data contracts exist at this location."
            )

    def load_contract(self, contract_name: str) -> DataContract:
        """
        Load a specific data contract by name.

        Args:
            contract_name: Name of the contract file (without .yml extension).

        Returns:
            DataContract instance containing the parsed contract.

        Raises:
            FileNotFoundError: If the contract file does not exist.
            ValueError: If the contract file is invalid or malformed.
        """
        contract_path = self.contracts_dir / f"{contract_name}.yml"

        if not contract_path.exists():
            raise FileNotFoundError(
                f"Contract file not found: {contract_path}. Expected contract: {contract_name}.yml"
            )

        try:
            with open(contract_path, encoding="utf-8") as f:
                contract_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse contract file {contract_path}: {e}") from e

        if not isinstance(contract_data, dict):
            raise ValueError(
                f"Invalid contract structure in {contract_path}. "
                f"Expected a dictionary, got {type(contract_data).__name__}"
            )

        # Validate required top-level fields
        # Different contract types have different requirements:
        # - File-based/input contracts require file_format and file_extension
        # - Canonical/logical contracts do not require file_format and file_extension

        # Check if this is a canonical/logical contract
        is_canonical = str(contract_data.get("dataset_type", "")).startswith("canonical")

        if is_canonical:
            # Canonical contracts only require dataset_id and dataset_type
            required_fields = ["dataset_id", "dataset_type"]
        else:
            # File-based contracts require format and extension
            required_fields = ["dataset_id", "dataset_type", "file_format", "file_extension"]

        missing_fields = [field for field in required_fields if field not in contract_data]

        if missing_fields:
            raise ValueError(
                f"Contract {contract_path} is missing required fields: {missing_fields}"
            )

        return DataContract(contract_data, contract_path)

    def list_contracts(self) -> list[str]:
        """
        List all available contract names.

        Returns:
            List of contract names (without .yml extension).
        """
        if not self.contracts_dir.exists():
            return []

        contract_files = self.contracts_dir.glob("*.yml")
        return sorted([f.stem for f in contract_files])

    def load_all_contracts(self) -> dict[str, DataContract]:
        """
        Load all available contracts.

        Returns:
            Dictionary mapping contract names to DataContract instances.

        Raises:
            ValueError: If any contract file is invalid or malformed.
        """
        contracts = {}
        for contract_name in self.list_contracts():
            contracts[contract_name] = self.load_contract(contract_name)

        return contracts

    def get_contract_by_source(self, source: str) -> DataContract | None:
        """
        Find a contract by source name.

        Args:
            source: Source name (e.g., 'BBVA', 'Revolut').

        Returns:
            DataContract instance if found, None otherwise.
        """
        for contract_name in self.list_contracts():
            try:
                contract = self.load_contract(contract_name)
                # Skip canonical contracts - they don't have sources
                if contract.is_canonical():
                    continue
                if contract.source and contract.source.upper() == source.upper():
                    return contract
            except (ValueError, KeyError):
                # Skip contracts that can't be loaded or don't have source
                continue

        return None
