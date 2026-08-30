"""Excel file reader."""

from pathlib import Path

import pandas as pd

from fam_finance.contracts import DataContract
from fam_finance.readers.base import BaseReader


class ExcelReader(BaseReader):
    """
    Generic Excel file reader.

    Uses data contract configuration to parse Excel files with source-specific settings.
    """

    def read(self, file_path: Path, contract: DataContract) -> pd.DataFrame:
        """
        Read an Excel file using the provided data contract.

        Args:
            file_path: Path to the Excel file to read.
            contract: Data contract defining how to interpret the file.

        Returns:
            DataFrame containing the parsed data with original source column names.

        Raises:
            ValueError: If the file cannot be read or is invalid.
            FileNotFoundError: If the file does not exist.
        """
        if not file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {file_path}")

        if contract.file_format != "excel":
            raise ValueError(
                f"Contract file format '{contract.file_format}' does not match Excel reader"
            )

        # Get Excel configuration from contract
        excel_config = contract.excel_config or {}
        worksheet = excel_config.get("worksheet", 0)  # Default to first sheet
        header_row = excel_config.get("header_row", 0)
        skip_rows = excel_config.get("skip_rows", 0)

        # Build skiprows list if needed
        skiprows = None
        if skip_rows > 0:
            skiprows = list(range(skip_rows))

        try:
            df = pd.read_excel(
                file_path,
                sheet_name=worksheet,
                header=header_row if skiprows is None else 0,
                skiprows=skiprows,
                engine="openpyxl",
            )
        except Exception as e:
            raise ValueError(f"Failed to read Excel file {file_path}: {e}") from e

        # Basic validation
        if df.empty:
            allow_empty = contract.validation.get("allow_empty_file", False)
            if not allow_empty:
                raise ValueError(f"Excel file is empty: {file_path}")

        return df

    def supports_format(self, file_format: str) -> bool:
        """
        Check if this reader supports Excel format.

        Args:
            file_format: File format identifier.

        Returns:
            True if format is 'excel'.
        """
        return file_format.lower() == "excel"
