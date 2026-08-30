"""Base reader interface for all file format readers."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from fam_finance.contracts import DataContract


class BaseReader(ABC):
    """
    Abstract base class for file format readers.

    Readers are responsible for understanding file formats (CSV, Excel, etc.)
    and using data contract configuration to parse files into DataFrames.
    """

    @abstractmethod
    def read(self, file_path: Path, contract: DataContract) -> pd.DataFrame:
        """
        Read a file using the provided data contract.

        Args:
            file_path: Path to the file to read.
            contract: Data contract defining how to interpret the file.

        Returns:
            DataFrame containing the parsed data.

        Raises:
            ValueError: If the file cannot be read or is invalid.
            FileNotFoundError: If the file does not exist.
        """
        pass

    @abstractmethod
    def supports_format(self, file_format: str) -> bool:
        """
        Check if this reader supports the given file format.

        Args:
            file_format: File format identifier (e.g., 'csv', 'excel').

        Returns:
            True if this reader supports the format.
        """
        pass
