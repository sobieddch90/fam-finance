"""CSV file reader."""

from pathlib import Path

import pandas as pd

from fam_finance.contracts import DataContract
from fam_finance.readers.base import BaseReader


class CsvReader(BaseReader):
    """
    Generic CSV file reader.

    Uses data contract configuration to parse CSV files with source-specific settings.
    """

    def read(self, file_path: Path, contract: DataContract) -> pd.DataFrame:
        """
        Read a CSV file using the provided data contract.

        Args:
            file_path: Path to the CSV file to read.
            contract: Data contract defining how to interpret the file.

        Returns:
            DataFrame containing the parsed data with original source column names.

        Raises:
            ValueError: If the file cannot be read or is invalid.
            FileNotFoundError: If the file does not exist.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")

        if contract.file_format != "csv":
            raise ValueError(
                f"Contract file format '{contract.file_format}' does not match CSV reader"
            )

        # Get CSV configuration from contract
        csv_config = contract.csv_config or {}
        delimiter = csv_config.get("delimiter", ",")
        encoding = csv_config.get("encoding", "utf-8")
        header_row = csv_config.get("header_row", 0)
        skip_rows = csv_config.get("skip_rows", 0)

        # Build skiprows list if needed
        skiprows = None
        if skip_rows > 0:
            # Skip rows before the header
            skiprows = list(range(skip_rows))

        try:
            df = pd.read_csv(
                file_path,
                delimiter=delimiter,
                encoding=encoding,
                header=header_row if skiprows is None else 0,
                skiprows=skiprows,
            )
        except Exception as e:
            raise ValueError(f"Failed to read CSV file {file_path}: {e}") from e

        # Basic validation
        if df.empty:
            allow_empty = contract.validation.get("allow_empty_file", False)
            if not allow_empty:
                raise ValueError(f"CSV file is empty: {file_path}")

        return df

    def supports_format(self, file_format: str) -> bool:
        """
        Check if this reader supports CSV format.

        Args:
            file_format: File format identifier.

        Returns:
            True if format is 'csv'.
        """
        return file_format.lower() == "csv"
