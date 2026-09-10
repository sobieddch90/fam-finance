"""Single-file canonicalization pipeline for raw transaction files."""

from datetime import datetime
from pathlib import Path

import pandas as pd

from fam_finance.canonical import Canonicalizer, IngestionMetadata
from fam_finance.canonical.models import load_canonical_contract
from fam_finance.contracts import ContractLoader, DataContract
from fam_finance.readers import CsvReader, ExcelReader
from fam_finance.validation import InputValidator


def ingest_file(
    file_path: Path,
    account: str,
    currency: str = "EUR",
) -> pd.DataFrame:
    """
    Process a raw transaction file through the complete canonicalization pipeline.

    Args:
        file_path: Path to raw transaction file.
        account: Account identifier (required, must be explicitly provided).
        currency: Default currency for transactions (default: "EUR").

    Returns:
        Canonical transaction DataFrame.

    Raises:
        ValueError: If source cannot be resolved or is ambiguous.
        FileNotFoundError: If file or contracts cannot be found.
        ValidationError: If file validation fails.
    """
    file_path = Path(file_path)

    # Resolve source contract from filename
    loader = ContractLoader()
    source_contract = _resolve_source_contract(file_path, loader)

    # Delegate to contract-based ingestion
    return ingest_file_with_contract(
        file_path,
        source_contract,
        account,
        currency,
    )


def ingest_file_with_contract(
    file_path: Path,
    contract: DataContract,
    account: str,
    currency: str = "EUR",
    source_period: str | None = None,
) -> pd.DataFrame:
    """
    Process a file through canonicalization with an explicitly provided contract.

    This function allows the orchestrator to provide the already-resolved contract
    rather than inferring it from the filename.

    Args:
        file_path: Path to source file.
        contract: Data contract to use for processing.
        account: Account identifier (required, must be explicitly provided).
        currency: Default currency for transactions (default: "EUR").
        source_period: Optional explicit source period. If None, extracted from path.

    Returns:
        Canonical transaction DataFrame.

    Raises:
        FileNotFoundError: If file or contracts cannot be found.
        ValidationError: If file validation fails.
    """
    file_path = Path(file_path)

    # 1. Load canonical contract
    canonical_contract = load_canonical_contract()

    # 2. Select reader based on contract
    reader = _get_reader(contract)

    # 3. Read file
    df = reader.read(file_path, contract)

    # 4. Validate
    validator = InputValidator()
    validator.validate_all(file_path, contract, df)

    # 5. Create ingestion metadata
    metadata = _create_metadata(
        file_path,
        account,
        currency,
        source_period=source_period,
    )

    # 6. Canonicalize
    canonicalizer = Canonicalizer(canonical_contract)
    canonical_df = canonicalizer.canonicalize(
        df,
        contract,
        metadata,
    )

    return canonical_df


def _resolve_source_contract(
    file_path: Path,
    loader: ContractLoader,
) -> DataContract:
    """
    Resolve source contract by matching filename against known sources.

    Args:
        file_path: Path to file.
        loader: ContractLoader instance.

    Returns:
        Matched source contract.

    Raises:
        ValueError: If no source matches or multiple sources match.
    """
    filename_lower = file_path.name.lower()

    matches = []

    for contract_name in loader.list_contracts():
        contract = loader.load_contract(contract_name)

        # Skip canonical contracts.
        if contract.is_canonical():
            continue

        # Match the contract source against the filename.
        if contract.source and contract.source.lower() in filename_lower:
            matches.append((contract_name, contract))

    if len(matches) == 0:
        raise ValueError(
            f"Could not resolve source contract for file: {file_path.name}. "
            "No source contract matched the filename."
        )

    if len(matches) > 1:
        source_names = ", ".join(name for name, _ in matches)
        raise ValueError(
            f"Ambiguous source resolution for file: {file_path.name}. "
            f"Multiple contracts matched: {source_names}. "
            "Filename must uniquely identify a single source."
        )

    return matches[0][1]


def _get_reader(contract: DataContract) -> CsvReader | ExcelReader:
    """
    Select the appropriate reader for the contract's file format.

    Args:
        contract: Source data contract.

    Returns:
        Reader instance that supports the contract format.

    Raises:
        ValueError: If no reader supports the contract format.
    """
    readers = [CsvReader(), ExcelReader()]

    for reader in readers:
        if reader.supports_format(contract.file_format):
            return reader

    raise ValueError(
        f"No reader supports file format '{contract.file_format}' "
        f"for contract '{contract.dataset_id}'"
    )


def _create_metadata(
    file_path: Path,
    account: str,
    currency: str,
    source_period: str | None = None,
) -> IngestionMetadata:
    """
    Create ingestion metadata for canonicalization.

    Args:
        file_path: Path to source file.
        account: Account identifier.
        currency: Currency code.
        source_period: Optional explicit source period. If None, extracted from path.

    Returns:
        IngestionMetadata instance.
    """
    period = source_period if source_period is not None else _extract_period(file_path)

    return IngestionMetadata(
        account=account,
        source_file=str(file_path),
        source_period=period,
        ingestion_timestamp=datetime.now(),
        currency=currency,
    )


def _extract_period(file_path: Path) -> str:
    """
    Extract period from the file path's parent directory.

    Args:
        file_path: Path to file.

    Returns:
        Period string in YYYY-MM format or "unknown" if not found.
    """
    parent_name = file_path.parent.name

    if len(parent_name) != 7 or parent_name[4] != "-":
        return "unknown"

    year_part = parent_name[:4]
    month_part = parent_name[5:7]

    try:
        year = int(year_part)
        month = int(month_part)
    except ValueError:
        return "unknown"

    if 2000 <= year <= 2100 and 1 <= month <= 12:
        return parent_name

    return "unknown"